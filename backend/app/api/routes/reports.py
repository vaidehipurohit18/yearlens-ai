"""PDF report generation, private storage persistence, and short-lived signed download URLs."""

from __future__ import annotations

import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user, require_workspace_access
from app.api.routes.analytics import execute_analysis_pipeline
from app.core.config import Settings, get_settings
from app.core.exceptions import NotFoundError
from app.core.security import sha256_bytes
from app.database.models import ActionPlan, AnalysisRun, Insight, MonthlyMetric, Report, User
from app.database.session import get_db
from app.services.reports.pdf_builder import build_year_report_pdf
from app.services.storage.service import get_storage_backend

router = APIRouter(prefix="/reports", tags=["reports"])


class GenerateReportRequest(BaseModel):
    workspace_id: uuid.UUID
    target_year: int = Field(ge=2000, le=2100)
    title: str | None = Field(default=None, max_length=240)
    exclude_private: bool = True
    action_plan_id: uuid.UUID | None = None


class ReportResponse(BaseModel):
    id: uuid.UUID
    workspace_id: uuid.UUID
    analysis_run_id: uuid.UUID | None
    action_plan_id: uuid.UUID | None
    target_year: int
    title: str
    exclude_private: bool
    size_bytes: int
    sha256_hash: str
    status: str
    error_message: str | None
    created_at: datetime


class SignedDownloadResponse(BaseModel):
    report_id: uuid.UUID
    download_url: str
    expires_in_seconds: int


def _serialize_report(r: Report) -> ReportResponse:
    return ReportResponse(
        id=r.id,
        workspace_id=r.workspace_id,
        analysis_run_id=r.analysis_run_id,
        action_plan_id=r.action_plan_id,
        target_year=r.target_year,
        title=r.title,
        exclude_private=r.exclude_private,
        size_bytes=r.size_bytes,
        sha256_hash=r.sha256_hash,
        status=r.status,
        error_message=r.error_message,
        created_at=r.created_at,
    )


@router.get("", response_model=list[ReportResponse])
def list_reports(
    workspace_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ReportResponse]:
    require_workspace_access(db, workspace_id, user)
    rows = (
        db.execute(
            select(Report)
            .where(Report.workspace_id == workspace_id)
            .order_by(Report.created_at.desc())
        )
        .scalars()
        .all()
    )
    return [_serialize_report(r) for r in rows]


@router.post("/generate", response_model=ReportResponse, status_code=status.HTTP_201_CREATED)
def generate_report(
    payload: GenerateReportRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> ReportResponse:
    ws, _ = require_workspace_access(db, payload.workspace_id, user)

    latest_run = db.execute(
        select(AnalysisRun)
        .where(AnalysisRun.workspace_id == ws.id, AnalysisRun.target_year == payload.target_year)
        .order_by(AnalysisRun.created_at.desc())
    ).scalars().first()
    if latest_run is None:
        latest_run, metrics = execute_analysis_pipeline(
            db,
            workspace_id=ws.id,
            user_id=user.id,
            target_year=payload.target_year,
            include_ai=False,
            is_synthetic=ws.is_synthetic,
            settings=settings,
        )
    else:
        metrics = list(
            db.execute(
                select(MonthlyMetric)
                .where(MonthlyMetric.analysis_run_id == latest_run.id)
                .order_by(MonthlyMetric.month.asc())
            )
            .scalars()
            .all()
        )

    insights = list(
        db.execute(
            select(Insight)
            .where(Insight.workspace_id == ws.id)
            .order_by(Insight.created_at.desc())
            .limit(40)
        )
        .scalars()
        .all()
    )

    plan = None
    if payload.action_plan_id is not None:
        plan = db.get(ActionPlan, payload.action_plan_id)
        if plan is None or plan.workspace_id != ws.id:
            raise NotFoundError("Referenced action plan not found in this workspace.")

    report_title = (payload.title or f"YearLens AI — {payload.target_year} Year in Review").strip()
    pdf_bytes = build_year_report_pdf(
        title=report_title,
        target_year=payload.target_year,
        workspace_name=ws.name,
        is_synthetic=ws.is_synthetic,
        exclude_private=payload.exclude_private,
        summary=latest_run.summary_payload or {},
        monthly_metrics=metrics,
        insights=insights,
        action_plan=plan,
    )

    report_id = uuid.uuid4()
    storage_key = f"workspaces/{ws.id}/reports/{report_id}/yearlens_{payload.target_year}.pdf"
    storage = get_storage_backend(settings)
    storage.upload_bytes(storage_key, pdf_bytes, "application/pdf")
    try:
        rep = Report(
            id=report_id,
            workspace_id=ws.id,
            created_by_user_id=user.id,
            analysis_run_id=latest_run.id,
            action_plan_id=plan.id if plan else None,
            target_year=payload.target_year,
            title=report_title[:240],
            exclude_private=payload.exclude_private,
            storage_bucket=storage.bucket,
            storage_key=storage_key,
            size_bytes=len(pdf_bytes),
            sha256_hash=sha256_bytes(pdf_bytes),
            status="generated",
        )
        db.add(rep)
        db.commit()
        db.refresh(rep)
        return _serialize_report(rep)
    except Exception:
        db.rollback()
        try:
            storage.delete_object(storage_key)
        except Exception:
            pass
        raise


@router.get("/{report_id}", response_model=ReportResponse)
def get_report(
    report_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ReportResponse:
    rep = db.get(Report, report_id)
    if rep is None:
        raise NotFoundError("Report not found.")
    require_workspace_access(db, rep.workspace_id, user)
    return _serialize_report(rep)


@router.get("/{report_id}/download", response_model=SignedDownloadResponse)
def get_report_download_url(
    report_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> SignedDownloadResponse:
    rep = db.get(Report, report_id)
    if rep is None:
        raise NotFoundError("Report not found.")
    require_workspace_access(db, rep.workspace_id, user)
    storage = get_storage_backend(settings)
    expires = settings.signed_url_expires_seconds
    signed_url = storage.create_signed_url(rep.storage_key, expires)
    return SignedDownloadResponse(
        report_id=rep.id,
        download_url=signed_url,
        expires_in_seconds=expires,
    )


@router.delete("/{report_id}", status_code=status.HTTP_200_OK)
def delete_report(
    report_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    rep = db.get(Report, report_id)
    if rep is None:
        raise NotFoundError("Report not found.")
    require_workspace_access(db, rep.workspace_id, user)
    key = rep.storage_key
    db.delete(rep)
    db.commit()
    storage = get_storage_backend()
    try:
        storage.delete_object(key)
    except Exception:
        pass
    return {"status": "deleted", "report_id": str(report_id)}
