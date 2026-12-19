"""Pydantic structured-output schemas for Gemini API responses."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

EpistemicClassification = Literal["FACT", "INTERPRETATION", "HYPOTHESIS", "INSUFFICIENT_EVIDENCE"]


class StructuredInsightOutput(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    description: str = Field(min_length=10, max_length=2000)
    classification: EpistemicClassification
    category: str = Field(default="pattern", max_length=64)
    period_label: str = Field(default="", max_length=80)
    evidence_record_ids: list[str] = Field(
        default_factory=list,
        description="Exact UUIDs copied verbatim from the provided evidence list. Never invent IDs.",
    )
    limitations: list[str] = Field(default_factory=list)


class YearAnalysisAIOutput(BaseModel):
    executive_summary: str = Field(min_length=10, max_length=2500)
    insights: list[StructuredInsightOutput] = Field(default_factory=list, max_length=12)
    blind_spots: list[str] = Field(default_factory=list, max_length=8)
    missing_information: list[str] = Field(default_factory=list, max_length=8)


class InsightInterpretationAIOutput(BaseModel):
    interpretation: str = Field(min_length=10, max_length=2000)
    classification: EpistemicClassification
    evidence_record_ids: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)


class AskYourYearAIOutput(BaseModel):
    answer: str = Field(min_length=5, max_length=3000)
    classification: EpistemicClassification
    cited_record_ids: list[str] = Field(
        default_factory=list,
        description="Exact UUIDs copied verbatim from the retrieved user records. Leave empty if none support the claim.",
    )
    limitations: list[str] = Field(default_factory=list)
    follow_up_questions: list[str] = Field(default_factory=list, max_length=4)


class RealityCheckAIOutput(BaseModel):
    revised_interpretation: str = Field(min_length=10, max_length=2500)
    revised_classification: EpistemicClassification
    what_changed: str = Field(min_length=5, max_length=1000)
    what_remained_unchanged: str = Field(min_length=5, max_length=1000)
    cited_record_ids: list[str] = Field(default_factory=list)
    user_context_assessment: str = Field(
        min_length=5,
        max_length=1000,
        description="Explicitly note how unverified user context affected the interpretation without treating it as verified source evidence.",
    )
    limitations: list[str] = Field(default_factory=list)


class PlanPriorityItem(BaseModel):
    title: str = Field(max_length=160)
    rationale: str = Field(max_length=600)
    referenced_insight_ids: list[str] = Field(default_factory=list)


class MonthlyMilestoneItem(BaseModel):
    month: int = Field(ge=1, le=12)
    focus: str = Field(max_length=200)
    milestone: str = Field(max_length=400)


class RiskItem(BaseModel):
    risk: str = Field(max_length=300)
    mitigation: str = Field(max_length=400)


class YearAheadPlanAIOutput(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    summary: str = Field(min_length=10, max_length=2000)
    priorities: list[PlanPriorityItem] = Field(default_factory=list, max_length=8)
    monthly_milestones: list[MonthlyMilestoneItem] = Field(default_factory=list, max_length=12)
    suggested_habits: list[str] = Field(default_factory=list, max_length=8)
    goals_to_continue: list[str] = Field(default_factory=list, max_length=8)
    goals_to_reconsider: list[str] = Field(default_factory=list, max_length=8)
    risks: list[RiskItem] = Field(default_factory=list, max_length=8)
    progress_indicators: list[str] = Field(default_factory=list, max_length=10)
    referenced_insight_ids: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
