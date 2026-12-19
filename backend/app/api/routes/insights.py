"""Insights and resolved evidence routes."""

from __future__ import annotations

import uuid
from datetime import date, datetime

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user, require_workspace_access
from app.api.routes.analytics import execute_analysis_pipeline
from app.core.config import Settings, get_settings
from app.core.exceptions import NotFoundError
from app.database.models import DataSource, Evidence, ExtractedRecord, Insight, User
from app.database.session import get_db

router = APIRouter(prefix="/insights", tags=["insights"])


class GenerateInsightsRequest(BaseModel):
    workspace_id: uuid.UUID
    year: int = Field(ge=2000, le=2100)
    include_ai: bool = True
    force_refresh: bool = False


class EvidenceItemResponse(BaseModel):
    id: uuid.UUID
    extracted_record_id: uuid.UUID
    source_id: uuid.UUID
    source_name: str | None
    record_type: str | None
    record_date: date | None
    source_ref: str | None
    excerpt: str
    relevance_note: str
    evidence_role: str


class InsightResponse(BaseModel):
    id: uuid.UUID
    workspace_id: uuid.UUID
    analysis_run_id: uuid.UUID | None
    title: str
    description: str
    classification: str
    category: str
    period_label: str
    period_start: date | None
    period_end: date | None
    supporting_metric_ids: list[str]
    source_ids: list[str]
    evidence_count: int
    confidence_level: str
    confidence_score: float
    confidence_rationale: dict
    limitations: list[str]
    is_private: bool
    generated_by: str
    is_synthetic: bool
    supersedes_insight_id: uuid.UUID | None
    created_at: datetime
    evidence: list[EvidenceItemResponse] = []


class PaginatedInsightsResponse(BaseModel):
    items: list[InsightResponse]
    total: int
    page: int
    page_size: int


def serialize_insight(db: Session, ins: Insight, *, include_evidence: bool = False) -> InsightResponse:
    ev_rows = (
        db.execute(select(Evidence).where(Evidence.insight_id == ins.id))
        .scalars()
        .all()
    )
    ev_items: list[EvidenceItemResponse] = []
    if include_evidence and ev_rows:
        rec_ids = [e.extracted_record_id for e in ev_rows]
        src_ids = list({e.source_id for e in ev_rows})
        recs = {
            r.id: r
            for r in db.execute(select(ExtractedRecord).where(ExtractedRecord.id.in_(rec_ids))).scalars().all()
        }
        srcs = {
            s.id: s
            for s in db.execute(select(DataSource).where(DataSource.id.in_(src_ids))).scalars().all()
        }
        for e in ev_rows:
            rec = recs.get(e.extracted_record_id)
            src = srcs.get(e.source_id)
            ev_items.append(
                EvidenceItemResponse(
                    id=e.id,
                    extracted_record_id=e.extracted_record_id,
                    source_id=e.source_id,
                    source_name=src.name if src else None,
                    record_type=rec.record_type if rec else None,
                    record_date=rec.record_date if rec else None,
                    source_ref=rec.source_ref if rec else None,
                    excerpt=e.excerpt,
                    relevance_note=e.relevance_note,
                    evidence_role=e.evidence_role,
                )
            )
    return InsightResponse(
        id=ins.id,
        workspace_id=ins.workspace_id,
        analysis_run_id=ins.analysis_run_id,
        title=ins.title,
        description=ins.description,
        classification=ins.classification,
        category=ins.category,
        period_label=ins.period_label,
        period_start=ins.period_start,
        period_end=ins.period_end,
        supporting_metric_ids=ins.supporting_metric_ids or [],
        source_ids=ins.source_ids or [],
        evidence_count=len(ev_rows),
        confidence_level=ins.confidence_level,
        confidence_score=ins.confidence_score,
        confidence_rationale=ins.confidence_rationale or {},
        limitations=ins.limitations or [],
        is_private=ins.is_private,
        generated_by=ins.generated_by,
        is_synthetic=ins.is_synthetic,
        supersedes_insight_id=ins.supersedes_insight_id,
        created_at=ins.created_at,
        evidence=ev_items,
    )


@router.get("", response_model=PaginatedInsightsResponse)
def list_insights(
    workspace_id: uuid.UUID,
    classification: str | None = None,
    analysis_run_id: uuid.UUID | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PaginatedInsightsResponse:
    require_workspace_access(db, workspace_id, user)
    filters = [Insight.workspace_id == workspace_id]
    if classification:
        filters.append(Insight.classification == classification.strip().upper())
    if analysis_run_id is not None:
        filters.append(Insight.analysis_run_id == analysis_run_id)

    total = db.execute(select(func.count(Insight.id)).where(*filters)).scalar_one()
    rows = (
        db.execute(
            select(Insight)
            .where(*filters)
            .order_by(Insight.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        .scalars()
        .all()
    )
    return PaginatedInsightsResponse(
        items=[serialize_insight(db, ins, include_evidence=False) for ins in rows],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{insight_id}", response_model=InsightResponse)
def get_insight(
    insight_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> InsightResponse:
    ins = db.get(Insight, insight_id)
    if ins is None:
        raise NotFoundError("Insight not found.")
    require_workspace_access(db, ins.workspace_id, user)
    return serialize_insight(db, ins, include_evidence=True)


@router.post("/generate")
def generate_insights(
    payload: GenerateInsightsRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> dict:
    ws, _ = require_workspace_access(db, payload.workspace_id, user)
    run, _ = execute_analysis_pipeline(
        db,
        workspace_id=ws.id,
        user_id=user.id,
        target_year=payload.year,
        include_ai=payload.include_ai,
        force_refresh=payload.force_refresh,
        is_synthetic=ws.is_synthetic,
        settings=settings,
    )
    ins_rows = (
        db.execute(
            select(Insight)
            .where(Insight.analysis_run_id == run.id)
            .order_by(Insight.created_at.asc())
        )
        .scalars()
        .all()
    )
    return {
        "analysis_run_id": str(run.id),
        "status": run.status,
        "ai_status": run.ai_status,
        "ai_model": run.ai_model,
        "ai_error": run.ai_error,
        "insight_count": len(ins_rows),
        "insights": [serialize_insight(db, i, include_evidence=True) for i in ins_rows],
    }
