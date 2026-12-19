"""Demonstration workspace seeding, status, reset, and expected-results verification routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.core.config import Settings, get_settings
from app.database.models import DataSource, ExtractedRecord, Insight, UploadedFile, User, Workspace
from app.database.session import get_db
from app.services.demo.service import (
    load_expected_results,
    reset_demo_workspace,
    seed_demo_workspace,
)

router = APIRouter(prefix="/demo", tags=["demo"])


@router.get("/status")
def get_demo_status(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    ws = db.execute(
        select(Workspace).where(
            Workspace.owner_user_id == user.id,
            Workspace.is_demo.is_(True),
        )
    ).scalars().first()
    if ws is None:
        return {
            "exists": False,
            "is_synthetic": True,
            "workspace_id": None,
            "source_count": 0,
            "file_count": 0,
            "record_count": 0,
            "insight_count": 0,
        }
    return {
        "exists": True,
        "is_synthetic": ws.is_synthetic,
        "workspace_id": str(ws.id),
        "default_year": ws.default_year,
        "source_count": db.execute(select(func.count(DataSource.id)).where(DataSource.workspace_id == ws.id)).scalar_one(),
        "file_count": db.execute(select(func.count(UploadedFile.id)).where(UploadedFile.workspace_id == ws.id)).scalar_one(),
        "record_count": db.execute(select(func.count(ExtractedRecord.id)).where(ExtractedRecord.workspace_id == ws.id)).scalar_one(),
        "insight_count": db.execute(select(func.count(Insight.id)).where(Insight.workspace_id == ws.id)).scalar_one(),
    }


@router.post("/seed")
def seed_demo(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> dict:
    return seed_demo_workspace(db, user, settings=settings)


@router.post("/reset")
def reset_demo(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> dict:
    return reset_demo_workspace(db, user, settings=settings)


@router.get("/expected-results")
def get_expected_results() -> dict:
    return load_expected_results()
