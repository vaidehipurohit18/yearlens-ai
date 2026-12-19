"""Year Ahead personalized action planning routes."""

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
from app.database.models import ActionPlan, AnalysisRun, Insight, User
from app.database.session import get_db
from app.services.ai.schemas import YearAheadPlanAIOutput
from app.services.ai.service import generate_year_ahead_plan_ai

router = APIRouter(prefix="/plans", tags=["plans"])


class GeneratePlanRequest(BaseModel):
    workspace_id: uuid.UUID
    source_year: int = Field(ge=2000, le=2100)
    target_year: int = Field(ge=2001, le=2101)
    focus_notes: str = Field(default="", max_length=1000)


class UpdatePlanRequest(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=240)
    summary: str | None = Field(default=None, max_length=3000)
    priorities: list[dict] | None = None
    monthly_milestones: list[dict] | None = None
    suggested_habits: list[str] | None = None
    goals_to_continue: list[str] | None = None
    goals_to_reconsider: list[str] | None = None
    risks: list[dict] | None = None
    progress_indicators: list[str] | None = None


class PlanResponse(BaseModel):
    id: uuid.UUID
    workspace_id: uuid.UUID
    analysis_run_id: uuid.UUID | None
    source_year: int
    target_year: int
    title: str
    summary: str
    priorities: list
    monthly_milestones: list
    suggested_habits: list
    goals_to_continue: list
    goals_to_reconsider: list
    risks: list
    progress_indicators: list
    referenced_insight_ids: list[str]
    generated_by: str
    ai_model: str | None
    limitations: list[str]
    created_at: datetime
    updated_at: datetime


def _serialize_plan(p: ActionPlan) -> PlanResponse:
    return PlanResponse(
        id=p.id,
        workspace_id=p.workspace_id,
        analysis_run_id=p.analysis_run_id,
        source_year=p.source_year,
        target_year=p.target_year,
        title=p.title,
        summary=p.summary,
        priorities=p.priorities or [],
        monthly_milestones=p.monthly_milestones or [],
        suggested_habits=p.suggested_habits or [],
        goals_to_continue=p.goals_to_continue or [],
        goals_to_reconsider=p.goals_to_reconsider or [],
        risks=p.risks or [],
        progress_indicators=p.progress_indicators or [],
        referenced_insight_ids=p.referenced_insight_ids or [],
        generated_by=p.generated_by,
        ai_model=p.ai_model,
        limitations=p.limitations or [],
        created_at=p.created_at,
        updated_at=p.updated_at,
    )


@router.get("", response_model=list[PlanResponse])
def list_plans(
    workspace_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[PlanResponse]:
    require_workspace_access(db, workspace_id, user)
    rows = (
        db.execute(
            select(ActionPlan)
            .where(ActionPlan.workspace_id == workspace_id)
            .order_by(ActionPlan.created_at.desc())
        )
        .scalars()
        .all()
    )
    return [_serialize_plan(p) for p in rows]


@router.post("/generate", response_model=PlanResponse, status_code=status.HTTP_201_CREATED)
def generate_plan(
    payload: GeneratePlanRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> PlanResponse:
    ws, _ = require_workspace_access(db, payload.workspace_id, user)

    latest_run = db.execute(
        select(AnalysisRun)
        .where(AnalysisRun.workspace_id == ws.id, AnalysisRun.target_year == payload.source_year)
        .order_by(AnalysisRun.created_at.desc())
    ).scalars().first()
    if latest_run is None:
        latest_run, _ = execute_analysis_pipeline(
            db,
            workspace_id=ws.id,
            user_id=user.id,
            target_year=payload.source_year,
            include_ai=False,
            is_synthetic=ws.is_synthetic,
            settings=settings,
        )

    insights = (
        db.execute(
            select(Insight)
            .where(Insight.workspace_id == ws.id)
            .order_by(Insight.created_at.desc())
            .limit(30)
        )
        .scalars()
        .all()
    )
    valid_insight_ids = {str(i.id) for i in insights}

    ai_res = generate_year_ahead_plan_ai(
        source_year=payload.source_year,
        target_year=payload.target_year,
        analytics_summary=latest_run.summary_payload,
        insights=list(insights),
        focus_notes=payload.focus_notes,
        settings=settings,
    )
    parsed: YearAheadPlanAIOutput = ai_res.parsed  # type: ignore[assignment]

    # Filter referenced insight IDs strictly to actual stored insights in this workspace
    cleaned_priorities = []
    for item in parsed.priorities:
        d = item.model_dump()
        d["referenced_insight_ids"] = [iid for iid in d.get("referenced_insight_ids", []) if iid in valid_insight_ids]
        cleaned_priorities.append(d)

    verified_refs = [iid for iid in parsed.referenced_insight_ids if iid in valid_insight_ids]

    plan = ActionPlan(
        workspace_id=ws.id,
        created_by_user_id=user.id,
        analysis_run_id=latest_run.id,
        source_year=payload.source_year,
        target_year=payload.target_year,
        title=parsed.title[:240],
        summary=parsed.summary,
        priorities=cleaned_priorities,
        monthly_milestones=[m.model_dump() for m in parsed.monthly_milestones],
        suggested_habits=parsed.suggested_habits,
        goals_to_continue=parsed.goals_to_continue,
        goals_to_reconsider=parsed.goals_to_reconsider,
        risks=[r.model_dump() for r in parsed.risks],
        progress_indicators=parsed.progress_indicators,
        referenced_insight_ids=verified_refs,
        generated_by="gemini",
        ai_model=ai_res.model,
        limitations=parsed.limitations,
    )
    db.add(plan)
    db.commit()
    db.refresh(plan)
    return _serialize_plan(plan)


@router.get("/{plan_id}", response_model=PlanResponse)
def get_plan(
    plan_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PlanResponse:
    plan = db.get(ActionPlan, plan_id)
    if plan is None:
        raise NotFoundError("Action plan not found.")
    require_workspace_access(db, plan.workspace_id, user)
    return _serialize_plan(plan)


@router.patch("/{plan_id}", response_model=PlanResponse)
def update_plan(
    plan_id: uuid.UUID,
    payload: UpdatePlanRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PlanResponse:
    plan = db.get(ActionPlan, plan_id)
    if plan is None:
        raise NotFoundError("Action plan not found.")
    require_workspace_access(db, plan.workspace_id, user)

    for field_name in (
        "title",
        "summary",
        "priorities",
        "monthly_milestones",
        "suggested_habits",
        "goals_to_continue",
        "goals_to_reconsider",
        "risks",
        "progress_indicators",
    ):
        val = getattr(payload, field_name)
        if val is not None:
            setattr(plan, field_name, val.strip() if isinstance(val, str) else val)

    db.commit()
    db.refresh(plan)
    return _serialize_plan(plan)


@router.delete("/{plan_id}", status_code=status.HTTP_200_OK)
def delete_plan(
    plan_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    plan = db.get(ActionPlan, plan_id)
    if plan is None:
        raise NotFoundError("Action plan not found.")
    require_workspace_access(db, plan.workspace_id, user)
    db.delete(plan)
    db.commit()
    return {"status": "deleted", "plan_id": str(plan_id)}
