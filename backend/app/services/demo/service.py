"""Idempotent synthetic demo workspace seeding and safe reset service."""

from __future__ import annotations

import json
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.routes.analytics import execute_analysis_pipeline
from app.api.routes.uploads import ingest_bytes_into_source
from app.core.config import BACKEND_ROOT, Settings, get_settings
from app.database.models import (
    ActionPlan,
    AnalysisRun,
    Conversation,
    DataSource,
    ExtractedRecord,
    Insight,
    InsightFeedback,
    Report,
    UploadedFile,
    User,
    Workspace,
    WorkspaceMember,
)
from app.services.storage.service import get_storage_backend

DEMO_DATA_DIR = BACKEND_ROOT / "demo_data"

DEMO_FILES = [
    ("journal_2025.md", "journal", "text/markdown", "Synthetic Journal & Reflections (2025)"),
    ("calendar_2025.ics", "calendar", "text/calendar", "Synthetic Calendar Export (2025)"),
    ("goals_and_milestones_2025.csv", "goals", "text/csv", "Synthetic Goals, Milestones & Achievements (2025)"),
    ("expenses_2025.csv", "expenses", "text/csv", "Synthetic Expenses Log (2025)"),
]


def load_expected_results() -> dict:
    path = DEMO_DATA_DIR / "expected_results.json"
    if not path.exists():
        return {"error": "expected_results.json not found"}
    return json.loads(path.read_text(encoding="utf-8"))


def get_or_create_user_demo_workspace(db: Session, user: User) -> Workspace:
    """Each user/evaluator gets an isolated demo workspace so concurrent evaluators never collide."""
    ws = db.execute(
        select(Workspace).where(
            Workspace.owner_user_id == user.id,
            Workspace.is_demo.is_(True),
        )
    ).scalars().first()
    if ws is not None:
        return ws

    ws = Workspace(
        name="YearLens Synthetic Demo (2025)",
        description=(
            "Isolated demonstration workspace populated with synthetic sample data. "
            "Never represents real personal information."
        ),
        owner_user_id=user.id,
        default_year=2025,
        is_demo=True,
        is_synthetic=True,
    )
    db.add(ws)
    db.flush()
    db.add(WorkspaceMember(workspace_id=ws.id, user_id=user.id, role="owner"))
    db.commit()
    db.refresh(ws)
    return ws


def seed_demo_workspace(
    db: Session,
    user: User,
    *,
    settings: Settings | None = None,
) -> dict:
    """
    Idempotently pass the immutable synthetic sample files through the exact same
    validation, storage, extraction, normalisation, and deterministic analytics pipeline.
    """
    cfg = settings or get_settings()
    ws = get_or_create_user_demo_workspace(db, user)

    seeded_files: list[str] = []
    skipped_files: list[str] = []

    for filename, source_type, content_type, source_name in DEMO_FILES:
        file_path = DEMO_DATA_DIR / filename
        if not file_path.exists():
            continue

        # Check if this synthetic source file is already seeded in this user's demo workspace
        existing = db.execute(
            select(UploadedFile).where(
                UploadedFile.workspace_id == ws.id,
                UploadedFile.original_filename == filename,
                UploadedFile.is_synthetic.is_(True),
            )
        ).scalars().first()
        if existing is not None:
            skipped_files.append(filename)
            continue

        source = db.execute(
            select(DataSource).where(
                DataSource.workspace_id == ws.id,
                DataSource.name == source_name,
            )
        ).scalars().first()
        if source is None:
            source = DataSource(
                workspace_id=ws.id,
                created_by_user_id=user.id,
                name=source_name,
                source_type=source_type,
                description="Synthetic demonstration source (immutable template).",
                is_synthetic=True,
            )
            db.add(source)
            db.flush()

        data = file_path.read_bytes()
        ingest_bytes_into_source(
            db,
            workspace_id=ws.id,
            source=source,
            user_id=user.id,
            filename=filename,
            content_type=content_type,
            data=data,
            is_private=False,
            is_synthetic=True,
            allow_duplicate_file=True,
            settings=cfg,
        )
        seeded_files.append(filename)

    run, _ = execute_analysis_pipeline(
        db,
        workspace_id=ws.id,
        user_id=user.id,
        target_year=2025,
        include_ai=False,  # Deterministic facts only — never mislabel precomputed as live Gemini!
        force_refresh=bool(seeded_files),
        is_synthetic=True,
        settings=cfg,
    )

    return {
        "workspace_id": str(ws.id),
        "is_synthetic": True,
        "seeded_files": seeded_files,
        "skipped_existing_files": skipped_files,
        "analysis_run_id": str(run.id),
        "summary": run.summary_payload,
        "note": (
            "Synthetic demo dataset seeded using deterministic analytics only. "
            "New Gemini interpretations and Ask Your Year questions invoke the live model when configured."
        ),
    }


def reset_demo_workspace(
    db: Session,
    user: User,
    *,
    settings: Settings | None = None,
) -> dict:
    """Safely reset ONLY this user's own demo workspace and re-seed from immutable template files."""
    cfg = settings or get_settings()
    ws = get_or_create_user_demo_workspace(db, user)
    storage = get_storage_backend(cfg)

    # Collect storage keys to delete after DB cleanup
    file_keys = [
        k
        for k in db.execute(select(UploadedFile.storage_key).where(UploadedFile.workspace_id == ws.id))
        .scalars()
        .all()
        if k
    ]
    report_keys = [
        k
        for k in db.execute(select(Report.storage_key).where(Report.workspace_id == ws.id))
        .scalars()
        .all()
        if k
    ]

    from sqlalchemy import delete as sa_delete
    from app.database.models import Evidence, Message, MonthlyMetric

    # Delete in strict child-before-parent order for clean PostgreSQL & SQLite behavior (zero cascade warnings)
    for model in (
        Report,
        ActionPlan,
        InsightFeedback,
        Message,
        Conversation,
        Evidence,
        Insight,
        MonthlyMetric,
        AnalysisRun,
        ExtractedRecord,
        UploadedFile,
        DataSource,
    ):
        db.execute(sa_delete(model).where(model.workspace_id == ws.id))
    db.commit()

    for key in file_keys + report_keys:
        try:
            storage.delete_object(key)
        except Exception:
            pass

    return seed_demo_workspace(db, user, settings=cfg)
