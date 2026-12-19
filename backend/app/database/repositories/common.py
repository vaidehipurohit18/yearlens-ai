"""Reusable ownership-scoped repository helpers."""

from __future__ import annotations

import uuid
from typing import Iterable

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database.models import ExtractedRecord, Workspace, WorkspaceMember


def get_workspace_membership(
    db: Session, workspace_id: uuid.UUID, user_id: uuid.UUID
) -> WorkspaceMember | None:
    stmt = select(WorkspaceMember).where(
        WorkspaceMember.workspace_id == workspace_id,
        WorkspaceMember.user_id == user_id,
    )
    return db.execute(stmt).scalar_one_or_none()


def list_user_workspaces(db: Session, user_id: uuid.UUID) -> list[tuple[Workspace, str]]:
    stmt = (
        select(Workspace, WorkspaceMember.role)
        .join(WorkspaceMember, WorkspaceMember.workspace_id == Workspace.id)
        .where(WorkspaceMember.user_id == user_id)
        .order_by(Workspace.is_demo.asc(), Workspace.created_at.asc())
    )
    return [(row[0], row[1]) for row in db.execute(stmt).all()]


def compute_dataset_fingerprint(db: Session, workspace_id: uuid.UUID, target_year: int | None = None) -> str:
    """Compute a deterministic fingerprint of records for analysis caching."""
    import hashlib

    stmt = select(
        func.count(ExtractedRecord.id),
        func.max(ExtractedRecord.created_at),
    ).where(ExtractedRecord.workspace_id == workspace_id)
    if target_year is not None:
        stmt = stmt.where(
            (ExtractedRecord.record_year == target_year) | (ExtractedRecord.record_year.is_(None))
        )
    count, max_created = db.execute(stmt).one()
    hash_stmt = (
        select(ExtractedRecord.record_hash)
        .where(ExtractedRecord.workspace_id == workspace_id)
        .order_by(ExtractedRecord.record_hash.asc())
    )
    if target_year is not None:
        hash_stmt = hash_stmt.where(
            (ExtractedRecord.record_year == target_year) | (ExtractedRecord.record_year.is_(None))
        )
    hashes = [h for h in db.execute(hash_stmt).scalars().all() if h]
    digest = hashlib.sha256()
    digest.update(f"{workspace_id}:{target_year}:{count}:{max_created}".encode("utf-8"))
    for h in hashes:
        digest.update(h.encode("utf-8"))
    return digest.hexdigest()


def validate_accessible_records(
    db: Session, workspace_id: uuid.UUID, record_ids: Iterable[uuid.UUID]
) -> dict[uuid.UUID, ExtractedRecord]:
    """Return mapping of verified records strictly belonging to workspace_id."""
    ids = list({rid for rid in record_ids if rid is not None})
    if not ids:
        return {}
    stmt = select(ExtractedRecord).where(
        ExtractedRecord.workspace_id == workspace_id,
        ExtractedRecord.id.in_(ids),
    )
    return {rec.id: rec for rec in db.execute(stmt).scalars().all()}
