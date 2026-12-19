"""Analytics, insights, evidence, conversations, feedback, action plans, and reports ORM models."""

from __future__ import annotations

import uuid
from datetime import date, datetime

from sqlalchemy import (
    JSON,
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import GUID, Base, TimestampMixin, new_uuid, utcnow


class AnalysisRun(Base):
    __tablename__ = "analysis_runs"
    __table_args__ = (
        Index("ix_analysis_runs_ws_year_fp", "workspace_id", "target_year", "data_fingerprint"),
    )

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=new_uuid)
    workspace_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("workspaces.id", ondelete="CASCADE"), index=True, nullable=False
    )
    requested_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        GUID(), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    target_year: Mapped[int] = mapped_column(Integer, nullable=False)
    run_type: Mapped[str] = mapped_column(String(32), default="deterministic", nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="completed", nullable=False)
    data_fingerprint: Mapped[str] = mapped_column(String(64), nullable=False)
    summary_payload: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    analytics_payload: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    ai_model: Mapped[str | None] = mapped_column(String(120), nullable=True)
    ai_status: Mapped[str | None] = mapped_column(String(32), nullable=True)
    ai_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    prompt_tokens: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    completion_tokens: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_tokens: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    cached_from_run_id: Mapped[uuid.UUID | None] = mapped_column(
        GUID(), ForeignKey("analysis_runs.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    monthly_metrics: Mapped[list["MonthlyMetric"]] = relationship(
        back_populates="analysis_run", cascade="all, delete-orphan"
    )
    insights: Mapped[list["Insight"]] = relationship(
        back_populates="analysis_run", cascade="all, delete-orphan"
    )


class MonthlyMetric(Base):
    __tablename__ = "monthly_metrics"
    __table_args__ = (
        UniqueConstraint("analysis_run_id", "year", "month", name="uq_monthly_metrics_run_ym"),
        Index("ix_monthly_metrics_ws_ym", "workspace_id", "year", "month"),
    )

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=new_uuid)
    workspace_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("workspaces.id", ondelete="CASCADE"), index=True, nullable=False
    )
    analysis_run_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("analysis_runs.id", ondelete="CASCADE"), nullable=False
    )
    year: Mapped[int] = mapped_column(Integer, nullable=False)
    month: Mapped[int] = mapped_column(Integer, nullable=False)
    data_status: Mapped[str] = mapped_column(String(32), default="no_data", nullable=False)
    total_records: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    journal_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    calendar_event_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    activity_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    achievement_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    project_milestone_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    completed_milestone_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    goal_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    completed_goal_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    postponed_goal_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    habit_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    reflection_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    expense_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    # NULL means no expense data recorded (distinct from 0.0 recorded total)
    expense_total: Mapped[float | None] = mapped_column(Float, nullable=True)
    source_types_present: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    metrics_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    analysis_run: Mapped["AnalysisRun"] = relationship(back_populates="monthly_metrics")


class Insight(Base):
    __tablename__ = "insights"
    __table_args__ = (
        Index("ix_insights_ws_classification", "workspace_id", "classification"),
    )

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=new_uuid)
    workspace_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("workspaces.id", ondelete="CASCADE"), index=True, nullable=False
    )
    analysis_run_id: Mapped[uuid.UUID | None] = mapped_column(
        GUID(), ForeignKey("analysis_runs.id", ondelete="CASCADE"), index=True, nullable=True
    )
    title: Mapped[str] = mapped_column(String(240), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    classification: Mapped[str] = mapped_column(String(32), nullable=False)
    category: Mapped[str] = mapped_column(String(64), default="pattern", nullable=False)
    period_label: Mapped[str] = mapped_column(String(80), default="", nullable=False)
    period_start: Mapped[date | None] = mapped_column(Date, nullable=True)
    period_end: Mapped[date | None] = mapped_column(Date, nullable=True)
    supporting_metric_ids: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    source_ids: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    confidence_level: Mapped[str] = mapped_column(String(24), default="insufficient", nullable=False)
    confidence_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    confidence_rationale: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    limitations: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    is_private: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    generated_by: Mapped[str] = mapped_column(String(32), default="analytics_engine", nullable=False)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    supersedes_insight_id: Mapped[uuid.UUID | None] = mapped_column(
        GUID(), ForeignKey("insights.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    analysis_run: Mapped["AnalysisRun | None"] = relationship(back_populates="insights")
    evidence_items: Mapped[list["Evidence"]] = relationship(
        back_populates="insight", cascade="all, delete-orphan"
    )


class Evidence(Base):
    __tablename__ = "evidence"

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=new_uuid)
    workspace_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("workspaces.id", ondelete="CASCADE"), index=True, nullable=False
    )
    insight_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("insights.id", ondelete="CASCADE"), index=True, nullable=False
    )
    extracted_record_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("extracted_records.id", ondelete="CASCADE"), index=True, nullable=False
    )
    source_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("data_sources.id", ondelete="CASCADE"), nullable=False
    )
    excerpt: Mapped[str] = mapped_column(Text, default="", nullable=False)
    relevance_note: Mapped[str] = mapped_column(Text, default="", nullable=False)
    evidence_role: Mapped[str] = mapped_column(String(24), default="supports", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    insight: Mapped["Insight"] = relationship(back_populates="evidence_items")


class Conversation(TimestampMixin, Base):
    __tablename__ = "conversations"

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=new_uuid)
    workspace_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("workspaces.id", ondelete="CASCADE"), index=True, nullable=False
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    target_year: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str] = mapped_column(String(200), default="Ask Your Year", nullable=False)

    messages: Mapped[list["Message"]] = relationship(
        back_populates="conversation", cascade="all, delete-orphan", order_by="Message.created_at"
    )


class Message(Base):
    __tablename__ = "messages"

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=new_uuid)
    conversation_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("conversations.id", ondelete="CASCADE"), index=True, nullable=False
    )
    workspace_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("workspaces.id", ondelete="CASCADE"), index=True, nullable=False
    )
    role: Mapped[str] = mapped_column(String(16), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    classification: Mapped[str | None] = mapped_column(String(32), nullable=True)
    cited_evidence_ids: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    cited_source_ids: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    limitations: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    ai_model: Mapped[str | None] = mapped_column(String(120), nullable=True)
    ai_status: Mapped[str | None] = mapped_column(String(32), nullable=True)
    prompt_tokens: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    completion_tokens: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    conversation: Mapped["Conversation"] = relationship(back_populates="messages")


class InsightFeedback(TimestampMixin, Base):
    __tablename__ = "insight_feedback"

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=new_uuid)
    workspace_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("workspaces.id", ondelete="CASCADE"), index=True, nullable=False
    )
    insight_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("insights.id", ondelete="CASCADE"), index=True, nullable=False
    )
    user_id: Mapped[uuid.UUID | None] = mapped_column(
        GUID(), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    challenge_type: Mapped[str] = mapped_column(String(48), nullable=False)
    user_context: Mapped[str] = mapped_column(Text, nullable=False)
    original_interpretation: Mapped[str] = mapped_column(Text, nullable=False)
    original_classification: Mapped[str] = mapped_column(String(32), nullable=False)
    revised_insight_id: Mapped[uuid.UUID | None] = mapped_column(
        GUID(), ForeignKey("insights.id", ondelete="SET NULL"), nullable=True
    )
    revised_interpretation: Mapped[str | None] = mapped_column(Text, nullable=True)
    revised_classification: Mapped[str | None] = mapped_column(String(32), nullable=True)
    evidence_changes: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="submitted", nullable=False)
    ai_model: Mapped[str | None] = mapped_column(String(120), nullable=True)
    ai_error: Mapped[str | None] = mapped_column(Text, nullable=True)


class ActionPlan(TimestampMixin, Base):
    __tablename__ = "action_plans"

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=new_uuid)
    workspace_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("workspaces.id", ondelete="CASCADE"), index=True, nullable=False
    )
    created_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        GUID(), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    analysis_run_id: Mapped[uuid.UUID | None] = mapped_column(
        GUID(), ForeignKey("analysis_runs.id", ondelete="SET NULL"), nullable=True
    )
    source_year: Mapped[int] = mapped_column(Integer, nullable=False)
    target_year: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str] = mapped_column(String(240), nullable=False)
    summary: Mapped[str] = mapped_column(Text, default="", nullable=False)
    priorities: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    monthly_milestones: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    suggested_habits: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    goals_to_continue: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    goals_to_reconsider: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    risks: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    progress_indicators: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    referenced_insight_ids: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    generated_by: Mapped[str] = mapped_column(String(32), default="gemini", nullable=False)
    ai_model: Mapped[str | None] = mapped_column(String(120), nullable=True)
    limitations: Mapped[list] = mapped_column(JSON, default=list, nullable=False)


class Report(Base):
    __tablename__ = "reports"

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=new_uuid)
    workspace_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("workspaces.id", ondelete="CASCADE"), index=True, nullable=False
    )
    created_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        GUID(), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    analysis_run_id: Mapped[uuid.UUID | None] = mapped_column(
        GUID(), ForeignKey("analysis_runs.id", ondelete="SET NULL"), nullable=True
    )
    action_plan_id: Mapped[uuid.UUID | None] = mapped_column(
        GUID(), ForeignKey("action_plans.id", ondelete="SET NULL"), nullable=True
    )
    target_year: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str] = mapped_column(String(240), nullable=False)
    exclude_private: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    storage_bucket: Mapped[str] = mapped_column(String(128), nullable=False)
    storage_key: Mapped[str] = mapped_column(String(512), nullable=False)
    size_bytes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    sha256_hash: Mapped[str] = mapped_column(String(64), default="", nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="generated", nullable=False)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
