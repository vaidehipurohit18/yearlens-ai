"""Reality Check insight challenge, user context, and Gemini reassessment routes."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user, require_workspace_access
from app.core.config import Settings, get_settings
from app.core.exceptions import AIQuotaExceededError, AIUnavailableError, AIValidationError, NotFoundError
from app.database.models import Evidence, ExtractedRecord, Insight, InsightFeedback, User
from app.database.session import get_db
from app.services.ai.schemas import RealityCheckAIOutput
from app.services.ai.service import reassess_insight_ai, retrieve_relevant_records
from app.services.evidence.service import (
    compute_deterministic_confidence,
    resolve_and_filter_evidence_ids,
)

router = APIRouter(prefix="/feedback", tags=["feedback"])


class ChallengeInsightRequest(BaseModel):
    challenge_type: Literal["inaccurate", "missing_context", "misinterpreted", "disagree"]
    user_context: str = Field(min_length=5, max_length=2000)
    reassess: bool = True


class FeedbackResponse(BaseModel):
    id: uuid.UUID
    workspace_id: uuid.UUID
    insight_id: uuid.UUID
    challenge_type: str
    user_context: str
    original_interpretation: str
    original_classification: str
    revised_insight_id: uuid.UUID | None
    revised_interpretation: str | None
    revised_classification: str | None
    evidence_changes: dict
    status: str
    ai_model: str | None
    ai_error: str | None
    created_at: datetime
    updated_at: datetime


def _serialize_feedback(fb: InsightFeedback) -> FeedbackResponse:
    return FeedbackResponse(
        id=fb.id,
        workspace_id=fb.workspace_id,
        insight_id=fb.insight_id,
        challenge_type=fb.challenge_type,
        user_context=fb.user_context,
        original_interpretation=fb.original_interpretation,
        original_classification=fb.original_classification,
        revised_insight_id=fb.revised_insight_id,
        revised_interpretation=fb.revised_interpretation,
        revised_classification=fb.revised_classification,
        evidence_changes=fb.evidence_changes or {},
        status=fb.status,
        ai_model=fb.ai_model,
        ai_error=fb.ai_error,
        created_at=fb.created_at,
        updated_at=fb.updated_at,
    )


def _perform_reassessment(
    db: Session,
    fb: InsightFeedback,
    insight: Insight,
    settings: Settings,
) -> InsightFeedback:
    ev_rows = db.execute(select(Evidence).where(Evidence.insight_id == insight.id)).scalars().all()
    linked_ids = [e.extracted_record_id for e in ev_rows]
    linked_records = (
        db.execute(select(ExtractedRecord).where(ExtractedRecord.id.in_(linked_ids))).scalars().all()
        if linked_ids
        else []
    )
    all_ws_records = (
        db.execute(select(ExtractedRecord).where(ExtractedRecord.workspace_id == insight.workspace_id))
        .scalars()
        .all()
    )
    additional = retrieve_relevant_records(list(all_ws_records), fb.user_context, limit=15)

    try:
        ai_res = reassess_insight_ai(
            insight=insight,
            challenge_type=fb.challenge_type,
            user_context=fb.user_context,
            linked_records=list(linked_records),
            additional_records=additional,
            settings=settings,
        )
        parsed: RealityCheckAIOutput = ai_res.parsed  # type: ignore[assignment]
        verified_recs, rejected = resolve_and_filter_evidence_ids(
            db,
            workspace_id=insight.workspace_id,
            candidate_ids=parsed.cited_record_ids,
        )
        orig_set = {str(r.id) for r in linked_records}
        new_set = {str(r.id) for r in verified_recs}

        limitations = list(parsed.limitations)
        limitations.append("Revised using user-provided context (stored separately; not independently verified source evidence).")
        if rejected:
            limitations.append(f"Removed {len(rejected)} unverified evidence citation(s).")

        months_seen = len({r.record_month for r in all_ws_records if r.record_month})
        conf = compute_deterministic_confidence(
            classification=parsed.revised_classification,
            evidence_records=verified_recs,
            months_with_data_count=months_seen,
        )

        # Create a NEW revised insight record; NEVER overwrite the original insight or source records
        revised = Insight(
            workspace_id=insight.workspace_id,
            analysis_run_id=insight.analysis_run_id,
            title=f"[Revised] {insight.title}"[:240],
            description=parsed.revised_interpretation,
            classification=parsed.revised_classification,
            category=insight.category,
            period_label=insight.period_label,
            period_start=insight.period_start,
            period_end=insight.period_end,
            supporting_metric_ids=insight.supporting_metric_ids,
            source_ids=list({str(r.source_id) for r in verified_recs}),
            confidence_level=conf.level,
            confidence_score=conf.score,
            confidence_rationale=conf.rationale,
            limitations=limitations,
            is_private=insight.is_private,
            generated_by="reality_check",
            is_synthetic=insight.is_synthetic,
            supersedes_insight_id=insight.id,
        )
        db.add(revised)
        db.flush()
        for rec in verified_recs:
            db.add(
                Evidence(
                    workspace_id=insight.workspace_id,
                    insight_id=revised.id,
                    extracted_record_id=rec.id,
                    source_id=rec.source_id,
                    excerpt=(rec.content or rec.title)[:400],
                    relevance_note=f"Reality Check verified record ({rec.source_ref})",
                    evidence_role="supports",
                )
            )

        fb.revised_insight_id = revised.id
        fb.revised_interpretation = parsed.revised_interpretation
        fb.revised_classification = parsed.revised_classification
        fb.evidence_changes = {
            "added_record_ids": sorted(new_set - orig_set),
            "removed_record_ids": sorted(orig_set - new_set),
            "unchanged_record_ids": sorted(orig_set & new_set),
            "what_changed": parsed.what_changed,
            "what_remained_unchanged": parsed.what_remained_unchanged,
            "user_context_assessment": parsed.user_context_assessment,
            "user_context_verified_as_source": False,
        }
        fb.status = "reassessed"
        fb.ai_model = ai_res.model
        fb.ai_error = None
    except (AIUnavailableError, AIQuotaExceededError, AIValidationError) as exc:
        fb.status = "ai_unavailable"
        fb.ai_error = exc.message

    db.commit()
    db.refresh(fb)
    return fb


@router.get("", response_model=list[FeedbackResponse])
def list_feedback(
    workspace_id: uuid.UUID,
    insight_id: uuid.UUID | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[FeedbackResponse]:
    require_workspace_access(db, workspace_id, user)
    stmt = select(InsightFeedback).where(InsightFeedback.workspace_id == workspace_id)
    if insight_id is not None:
        stmt = stmt.where(InsightFeedback.insight_id == insight_id)
    rows = db.execute(stmt.order_by(InsightFeedback.created_at.desc())).scalars().all()
    return [_serialize_feedback(fb) for fb in rows]


@router.post("/insights/{insight_id}/challenge", response_model=FeedbackResponse, status_code=status.HTTP_201_CREATED)
def challenge_insight(
    insight_id: uuid.UUID,
    payload: ChallengeInsightRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> FeedbackResponse:
    insight = db.get(Insight, insight_id)
    if insight is None:
        raise NotFoundError("Insight not found.")
    require_workspace_access(db, insight.workspace_id, user)

    fb = InsightFeedback(
        workspace_id=insight.workspace_id,
        insight_id=insight.id,
        user_id=user.id,
        challenge_type=payload.challenge_type,
        user_context=payload.user_context.strip(),
        original_interpretation=insight.description,
        original_classification=insight.classification,
        status="submitted",
    )
    db.add(fb)
    db.commit()
    db.refresh(fb)

    if payload.reassess:
        fb = _perform_reassessment(db, fb, insight, settings)
    return _serialize_feedback(fb)


@router.post("/{feedback_id}/reassess", response_model=FeedbackResponse)
def reassess_feedback(
    feedback_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> FeedbackResponse:
    fb = db.get(InsightFeedback, feedback_id)
    if fb is None:
        raise NotFoundError("Feedback record not found.")
    require_workspace_access(db, fb.workspace_id, user)
    insight = db.get(Insight, fb.insight_id)
    if insight is None:
        raise NotFoundError("Original insight no longer exists.")
    fb = _perform_reassessment(db, fb, insight, settings)
    return _serialize_feedback(fb)


@router.get("/{feedback_id}", response_model=FeedbackResponse)
def get_feedback(
    feedback_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FeedbackResponse:
    fb = db.get(InsightFeedback, feedback_id)
    if fb is None:
        raise NotFoundError("Feedback record not found.")
    require_workspace_access(db, fb.workspace_id, user)
    return _serialize_feedback(fb)
