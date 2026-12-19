"""Export all 16 core ORM entities for Alembic metadata discovery."""

from app.database.models.auth import User, UserSession, Workspace, WorkspaceMember
from app.database.models.ingestion import DataSource, ExtractedRecord, UploadedFile
from app.database.models.intelligence import (
    ActionPlan,
    AnalysisRun,
    Conversation,
    Evidence,
    Insight,
    InsightFeedback,
    Message,
    MonthlyMetric,
    Report,
)

__all__ = [
    "User",
    "UserSession",
    "Workspace",
    "WorkspaceMember",
    "DataSource",
    "UploadedFile",
    "ExtractedRecord",
    "AnalysisRun",
    "MonthlyMetric",
    "Insight",
    "Evidence",
    "Conversation",
    "Message",
    "InsightFeedback",
    "ActionPlan",
    "Report",
]
