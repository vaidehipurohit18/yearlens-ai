"""Deterministic analytics and cached analysis-run routes."""

from __future__ import annotations

import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user, require_workspace_access
from app.core.config import Settings, get_settings
from app.core.exceptions import AIQuotaExceededError, AIUnavailableError, AIValidationError, NotFoundError
from app.database.base import utcnow
from app.database.models import (
    AnalysisRun,
    DataSource,
    Evidence,
    ExtractedRecord,
    Insight,
    MonthlyMetric,
    User,
)
from app.database.repositories.common import compute_dataset_fingerprint
from app.database.session import get_db
from app.services.ai.schemas import YearAnalysisAIOutput
from app.services.ai.service import run_year_analysis_ai
from app.services.analytics.engine import compute_year_analytics
from app.services.evidence.service import (
    compute_deterministic_confidence,
    resolve_and_filter_evidence_ids,
)

router = APIRouter(prefix="/analytics", tags=["analytics"])


class RunAnalyticsRequest(BaseModel):
    workspace_id: uuid.UUID
    year: int = Field(ge=2000, le=2100)
    include_ai: bool = False
    force_refresh: bool = False


class MonthlyMetricResponse(BaseModel):
    id: uuid.UUID
    year: int
    month: int
    data_status: str
    total_records: int
    journal_count: int
    calendar_event_count: int
    activity_count: int
    achievement_count: int
    project_milestone_count: int
    completed_milestone_count: int
    goal_count: int
    completed_goal_count: int
    postponed_goal_count: int
    habit_count: int
    reflection_count: int
    expense_count: int
    expense_total: float | None
    source_types_present: list[str]
    metrics_json: dict


class AnalysisRunResponse(BaseModel):
    id: uuid.UUID
    workspace_id: uuid.UUID
    target_year: int
    run_type: str
    status: str
    data_fingerprint: str
    summary_payload: dict
    analytics_payload: dict
    ai_model: str | None
    ai_status: str | None
    ai_error: str | None
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    cached_from_run_id: uuid.UUID | None
    created_at: datetime
    completed_at: datetime | None
    monthly_metrics: list[MonthlyMetricResponse] = []


def _serialize_metric(m: MonthlyMetric) -> MonthlyMetricResponse:
    return MonthlyMetricResponse(
        id=m.id,
        year=m.year,
        month=m.month,
        data_status=m.data_status,
        total_records=m.total_records,
        journal_count=m.journal_count,
        calendar_event_count=m.calendar_event_count,
        activity_count=m.activity_count,
        achievement_count=m.achievement_count,
        project_milestone_count=m.project_milestone_count,
        completed_milestone_count=m.completed_milestone_count,
        goal_count=m.goal_count,
        completed_goal_count=m.completed_goal_count,
        postponed_goal_count=m.postponed_goal_count,
        habit_count=m.habit_count,
        reflection_count=m.reflection_count,
        expense_count=m.expense_count,
        expense_total=m.expense_total,
        source_types_present=m.source_types_present or [],
        metrics_json=m.metrics_json or {},
    )


def _serialize_run(run: AnalysisRun, metrics: list[MonthlyMetric] | None = None) -> AnalysisRunResponse:
    return AnalysisRunResponse(
        id=run.id,
        workspace_id=run.workspace_id,
        target_year=run.target_year,
        run_type=run.run_type,
        status=run.status,
        data_fingerprint=run.data_fingerprint,
        summary_payload=run.summary_payload or {},
        analytics_payload=run.analytics_payload or {},
        ai_model=run.ai_model,
        ai_status=run.ai_status,
        ai_error=run.ai_error,
        prompt_tokens=run.prompt_tokens,
        completion_tokens=run.completion_tokens,
        total_tokens=run.total_tokens,
        cached_from_run_id=run.cached_from_run_id,
        created_at=run.created_at,
        completed_at=run.completed_at,
        monthly_metrics=[_serialize_metric(m) for m in (metrics or [])],
    )


def execute_analysis_pipeline(
    db: Session,
    *,
    workspace_id: uuid.UUID,
    user_id: uuid.UUID | None,
    target_year: int,
    include_ai: bool = False,
    force_refresh: bool = False,
    is_synthetic: bool = False,
    settings: Settings | None = None,
) -> tuple[AnalysisRun, list[MonthlyMetric]]:
    """Run deterministic analytics + optional Gemini synthesis with caching and evidence validation."""
    fp = compute_dataset_fingerprint(db, workspace_id, target_year)
    desired_type = "full_ai" if include_ai else "deterministic"

    if not force_refresh:
        cached = db.execute(
            select(AnalysisRun)
            .where(
                AnalysisRun.workspace_id == workspace_id,
                AnalysisRun.target_year == target_year,
                AnalysisRun.data_fingerprint == fp,
                AnalysisRun.run_type == desired_type,
                AnalysisRun.status == "completed",
            )
            .order_by(AnalysisRun.created_at.desc())
        ).scalars().first()
        if cached is not None:
            metrics = (
                db.execute(
                    select(MonthlyMetric)
                    .where(MonthlyMetric.analysis_run_id == cached.id)
                    .order_by(MonthlyMetric.month.asc())
                )
                .scalars()
                .all()
            )
            return cached, list(metrics)

    records = (
        db.execute(
            select(ExtractedRecord).where(ExtractedRecord.workspace_id == workspace_id)
        )
        .scalars()
        .all()
    )
    sources = (
        db.execute(select(DataSource).where(DataSource.workspace_id == workspace_id))
        .scalars()
        .all()
    )
    source_type_by_id = {s.id: s.source_type for s in sources}

    output = compute_year_analytics(
        list(records),
        target_year=target_year,
        source_type_by_id=source_type_by_id,
    )

    run = AnalysisRun(
        workspace_id=workspace_id,
        requested_by_user_id=user_id,
        target_year=target_year,
        run_type=desired_type,
        status="completed",
        data_fingerprint=fp,
        summary_payload=output.summary,
        analytics_payload=output.analytics_payload,
        ai_status="skipped" if not include_ai else "pending",
        created_at=utcnow(),
    )
    db.add(run)
    db.flush()

    metric_rows: list[MonthlyMetric] = []
    metric_id_by_month: dict[int, str] = {}
    for b in output.monthly:
        mm = MonthlyMetric(
            workspace_id=workspace_id,
            analysis_run_id=run.id,
            year=b.year,
            month=b.month,
            data_status=b.data_status,
            total_records=b.total_records,
            journal_count=b.journal_count,
            calendar_event_count=b.calendar_event_count,
            activity_count=b.activity_count,
            achievement_count=b.achievement_count,
            project_milestone_count=b.project_milestone_count,
            completed_milestone_count=b.completed_milestone_count,
            goal_count=b.goal_count,
            completed_goal_count=b.completed_goal_count,
            postponed_goal_count=b.postponed_goal_count,
            habit_count=b.habit_count,
            reflection_count=b.reflection_count,
            expense_count=b.expense_count,
            expense_total=b.expense_total,
            source_types_present=b.source_types_present,
            metrics_json=b.metrics_json,
        )
        db.add(mm)
        db.flush()
        metric_rows.append(mm)
        metric_id_by_month[b.month] = str(mm.id)

    months_with_data_count = output.summary["months_with_data_count"]
    records_by_id = {r.id: r for r in records}

    # Persist deterministic FACT & INSUFFICIENT_EVIDENCE insights
    for cand in output.fact_insights:
        verified_recs = [records_by_id[rid] for rid in cand.record_ids if rid in records_by_id]
        conf = compute_deterministic_confidence(
            classification=cand.classification,
            evidence_records=verified_recs,
            months_with_data_count=months_with_data_count,
        )
        ins = Insight(
            workspace_id=workspace_id,
            analysis_run_id=run.id,
            title=cand.title[:240],
            description=cand.description,
            classification=cand.classification,
            category=cand.category,
            period_label=cand.period_label,
            period_start=cand.period_start,
            period_end=cand.period_end,
            supporting_metric_ids=[
                metric_id_by_month[m] for m in cand.supporting_months if m in metric_id_by_month
            ],
            source_ids=[str(sid) for sid in cand.source_ids],
            confidence_level=conf.level,
            confidence_score=conf.score,
            confidence_rationale=conf.rationale,
            limitations=cand.limitations,
            is_private=any(r.is_private for r in verified_recs),
            generated_by="analytics_engine",
            is_synthetic=is_synthetic,
        )
        db.add(ins)
        db.flush()
        for rec in verified_recs:
            db.add(
                Evidence(
                    workspace_id=workspace_id,
                    insight_id=ins.id,
                    extracted_record_id=rec.id,
                    source_id=rec.source_id,
                    excerpt=(rec.content or rec.title)[:400],
                    relevance_note=f"Deterministic {cand.category} evidence ({rec.source_ref})",
                    evidence_role="supports",
                )
            )

    # Optional Gemini interpretation layer
    if include_ai:
        year_recs = [r for r in records if r.record_year == target_year]
        try:
            ai_res = run_year_analysis_ai(
                target_year=target_year,
                analytics_summary=output.analytics_payload,
                records=year_recs,
                settings=settings,
            )
            parsed: YearAnalysisAIOutput = ai_res.parsed  # type: ignore[assignment]
            run.ai_model = ai_res.model
            run.ai_status = "completed"
            run.prompt_tokens = ai_res.prompt_tokens
            run.completion_tokens = ai_res.completion_tokens
            run.total_tokens = ai_res.total_tokens
            run.analytics_payload = {
                **run.analytics_payload,
                "ai_executive_summary": parsed.executive_summary,
                "ai_blind_spots": parsed.blind_spots,
                "ai_missing_information": parsed.missing_information,
            }

            for item in parsed.insights:
                verified_recs, rejected = resolve_and_filter_evidence_ids(
                    db,
                    workspace_id=workspace_id,
                    candidate_ids=item.evidence_record_ids,
                )
                # Enforce epistemic honesty: downgrade unsupported FACT claims lacking evidence
                effective_cls = item.classification
                lims = list(item.limitations)
                if rejected:
                    lims.append(f"Removed {len(rejected)} unverified or inaccessible evidence reference(s).")
                if not verified_recs and effective_cls in {"FACT", "INTERPRETATION"}:
                    effective_cls = "INSUFFICIENT_EVIDENCE"
                    lims.append("Downgraded to INSUFFICIENT_EVIDENCE because no valid supporting record IDs resolved.")

                conf = compute_deterministic_confidence(
                    classification=effective_cls,
                    evidence_records=verified_recs,
                    months_with_data_count=months_with_data_count,
                )
                ins = Insight(
                    workspace_id=workspace_id,
                    analysis_run_id=run.id,
                    title=item.title[:240],
                    description=item.description,
                    classification=effective_cls,
                    category=item.category,
                    period_label=item.period_label or str(target_year),
                    supporting_metric_ids=[
                        metric_id_by_month[r.record_month]
                        for r in verified_recs
                        if r.record_month in metric_id_by_month
                    ][:12],
                    source_ids=list({str(r.source_id) for r in verified_recs}),
                    confidence_level=conf.level,
                    confidence_score=conf.score,
                    confidence_rationale=conf.rationale,
                    limitations=lims,
                    is_private=any(r.is_private for r in verified_recs),
                    generated_by="gemini",
                    is_synthetic=is_synthetic,
                )
                db.add(ins)
                db.flush()
                for rec in verified_recs:
                    db.add(
                        Evidence(
                            workspace_id=workspace_id,
                            insight_id=ins.id,
                            extracted_record_id=rec.id,
                            source_id=rec.source_id,
                            excerpt=(rec.content or rec.title)[:400],
                            relevance_note=f"AI-cited verified record ({rec.source_ref})",
                            evidence_role="supports",
                        )
                    )
        except (AIUnavailableError, AIQuotaExceededError, AIValidationError) as exc:
            # Deterministic analytics MUST remain available when Gemini fails
            run.status = "ai_unavailable"
            run.ai_status = "failed"
            run.ai_error = exc.message

    run.completed_at = utcnow()
    db.commit()
    db.refresh(run)
    return run, metric_rows


@router.post("/run", response_model=AnalysisRunResponse)
def run_analytics(
    payload: RunAnalyticsRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> AnalysisRunResponse:
    ws, _ = require_workspace_access(db, payload.workspace_id, user)
    run, metrics = execute_analysis_pipeline(
        db,
        workspace_id=ws.id,
        user_id=user.id,
        target_year=payload.year,
        include_ai=payload.include_ai,
        force_refresh=payload.force_refresh,
        is_synthetic=ws.is_synthetic,
        settings=settings,
    )
    return _serialize_run(run, metrics)


@router.get("/runs", response_model=list[AnalysisRunResponse])
def list_runs(
    workspace_id: uuid.UUID,
    year: int | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[AnalysisRunResponse]:
    require_workspace_access(db, workspace_id, user)
    stmt = select(AnalysisRun).where(AnalysisRun.workspace_id == workspace_id)
    if year is not None:
        stmt = stmt.where(AnalysisRun.target_year == year)
    runs = db.execute(stmt.order_by(AnalysisRun.created_at.desc()).limit(50)).scalars().all()
    return [_serialize_run(r) for r in runs]


@router.get("/runs/{run_id}", response_model=AnalysisRunResponse)
def get_run(
    run_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AnalysisRunResponse:
    run = db.get(AnalysisRun, run_id)
    if run is None:
        raise NotFoundError("Analysis run not found.")
    require_workspace_access(db, run.workspace_id, user)
    metrics = (
        db.execute(
            select(MonthlyMetric)
            .where(MonthlyMetric.analysis_run_id == run.id)
            .order_by(MonthlyMetric.month.asc())
        )
        .scalars()
        .all()
    )
    return _serialize_run(run, list(metrics))


@router.get("/summary")
def get_summary(
    workspace_id: uuid.UUID,
    year: int = Query(ge=2000, le=2100),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    ws, _ = require_workspace_access(db, workspace_id, user)
    latest = db.execute(
        select(AnalysisRun)
        .where(AnalysisRun.workspace_id == ws.id, AnalysisRun.target_year == year)
        .order_by(AnalysisRun.created_at.desc())
    ).scalars().first()
    if latest is None:
        latest, _ = execute_analysis_pipeline(
            db,
            workspace_id=ws.id,
            user_id=user.id,
            target_year=year,
            include_ai=False,
            is_synthetic=ws.is_synthetic,
        )
    return {
        "analysis_run_id": str(latest.id),
        "status": latest.status,
        "ai_status": latest.ai_status,
        "ai_error": latest.ai_error,
        "summary": latest.summary_payload,
        "analytics": latest.analytics_payload,
    }


@router.get("/monthly", response_model=list[MonthlyMetricResponse])
def get_monthly_metrics(
    workspace_id: uuid.UUID,
    year: int = Query(ge=2000, le=2100),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[MonthlyMetricResponse]:
    ws, _ = require_workspace_access(db, workspace_id, user)
    latest = db.execute(
        select(AnalysisRun)
        .where(AnalysisRun.workspace_id == ws.id, AnalysisRun.target_year == year)
        .order_by(AnalysisRun.created_at.desc())
    ).scalars().first()
    if latest is None:
        latest, metrics = execute_analysis_pipeline(
            db,
            workspace_id=ws.id,
            user_id=user.id,
            target_year=year,
            include_ai=False,
            is_synthetic=ws.is_synthetic,
        )
        return [_serialize_metric(m) for m in metrics]

    metrics = (
        db.execute(
            select(MonthlyMetric)
            .where(MonthlyMetric.analysis_run_id == latest.id)
            .order_by(MonthlyMetric.month.asc())
        )
        .scalars()
        .all()
    )
    return [_serialize_metric(m) for m in metrics]
