"""Data source management and extracted record inspection routes."""

from __future__ import annotations

import uuid
from datetime import date, datetime

from fastapi import APIRouter, Depends, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user, require_workspace_access
from app.core.exceptions import NotFoundError
from app.database.models import DataSource, ExtractedRecord, UploadedFile, User
from app.database.session import get_db
from app.services.storage.service import get_storage_backend

router = APIRouter(prefix="/sources", tags=["sources"])


class CreateSourceRequest(BaseModel):
    workspace_id: uuid.UUID
    name: str = Field(min_length=1, max_length=160)
    source_type: str = Field(default="mixed", max_length=48)
    description: str | None = Field(default=None, max_length=1000)


class UpdateSourceRequest(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=160)
    source_type: str | None = Field(default=None, max_length=48)
    description: str | None = Field(default=None, max_length=1000)


class SourceResponse(BaseModel):
    id: uuid.UUID
    workspace_id: uuid.UUID
    name: str
    source_type: str
    description: str | None
    is_synthetic: bool
    file_count: int
    record_count: int
    created_at: datetime
    updated_at: datetime


class RecordResponse(BaseModel):
    id: uuid.UUID
    workspace_id: uuid.UUID
    source_id: uuid.UUID
    uploaded_file_id: uuid.UUID | None
    record_type: str
    record_date: date | None
    end_date: date | None
    record_year: int | None
    record_month: int | None
    title: str
    content: str
    numeric_value: float | None
    unit: str | None
    currency: str | None
    status: str | None
    category: str | None
    is_private: bool
    attributes: dict
    source_ref: str
    extraction_status: str
    is_synthetic: bool
    created_at: datetime


class PaginatedRecordsResponse(BaseModel):
    items: list[RecordResponse]
    total: int
    page: int
    page_size: int


def _serialize_source(db: Session, src: DataSource) -> SourceResponse:
    file_count = db.execute(
        select(func.count(UploadedFile.id)).where(UploadedFile.source_id == src.id)
    ).scalar_one()
    record_count = db.execute(
        select(func.count(ExtractedRecord.id)).where(ExtractedRecord.source_id == src.id)
    ).scalar_one()
    return SourceResponse(
        id=src.id,
        workspace_id=src.workspace_id,
        name=src.name,
        source_type=src.source_type,
        description=src.description,
        is_synthetic=src.is_synthetic,
        file_count=file_count,
        record_count=record_count,
        created_at=src.created_at,
        updated_at=src.updated_at,
    )


def _serialize_record(rec: ExtractedRecord) -> RecordResponse:
    return RecordResponse(
        id=rec.id,
        workspace_id=rec.workspace_id,
        source_id=rec.source_id,
        uploaded_file_id=rec.uploaded_file_id,
        record_type=rec.record_type,
        record_date=rec.record_date,
        end_date=rec.end_date,
        record_year=rec.record_year,
        record_month=rec.record_month,
        title=rec.title,
        content=rec.content,
        numeric_value=rec.numeric_value,
        unit=rec.unit,
        currency=rec.currency,
        status=rec.status,
        category=rec.category,
        is_private=rec.is_private,
        attributes=rec.attributes or {},
        source_ref=rec.source_ref,
        extraction_status=rec.extraction_status,
        is_synthetic=rec.is_synthetic,
        created_at=rec.created_at,
    )


@router.get("", response_model=list[SourceResponse])
def list_sources(
    workspace_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[SourceResponse]:
    require_workspace_access(db, workspace_id, user)
    sources = (
        db.execute(
            select(DataSource)
            .where(DataSource.workspace_id == workspace_id)
            .order_by(DataSource.created_at.desc())
        )
        .scalars()
        .all()
    )
    return [_serialize_source(db, s) for s in sources]


@router.post("", response_model=SourceResponse, status_code=status.HTTP_201_CREATED)
def create_source(
    payload: CreateSourceRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SourceResponse:
    ws, _ = require_workspace_access(db, payload.workspace_id, user)
    src = DataSource(
        workspace_id=ws.id,
        created_by_user_id=user.id,
        name=payload.name.strip(),
        source_type=payload.source_type.strip().lower(),
        description=payload.description.strip() if payload.description else None,
        is_synthetic=ws.is_synthetic,
    )
    db.add(src)
    db.commit()
    db.refresh(src)
    return _serialize_source(db, src)


@router.get("/{source_id}", response_model=SourceResponse)
def get_source(
    source_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SourceResponse:
    src = db.get(DataSource, source_id)
    if src is None:
        raise NotFoundError("Data source not found.")
    require_workspace_access(db, src.workspace_id, user)
    return _serialize_source(db, src)


@router.patch("/{source_id}", response_model=SourceResponse)
def update_source(
    source_id: uuid.UUID,
    payload: UpdateSourceRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SourceResponse:
    src = db.get(DataSource, source_id)
    if src is None:
        raise NotFoundError("Data source not found.")
    require_workspace_access(db, src.workspace_id, user)
    if payload.name is not None:
        src.name = payload.name.strip()
    if payload.source_type is not None:
        src.source_type = payload.source_type.strip().lower()
    if payload.description is not None:
        src.description = payload.description.strip() or None
    db.commit()
    db.refresh(src)
    return _serialize_source(db, src)


@router.delete("/{source_id}", status_code=status.HTTP_200_OK)
def delete_source(
    source_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    src = db.get(DataSource, source_id)
    if src is None:
        raise NotFoundError("Data source not found.")
    require_workspace_access(db, src.workspace_id, user)

    storage = get_storage_backend()
    file_keys = [f.storage_key for f in src.files if f.storage_key]
    db.delete(src)
    db.commit()

    # Best-effort cleanup of stored objects after DB commit
    for key in file_keys:
        try:
            storage.delete_object(key)
        except Exception:
            pass
    return {"status": "deleted", "source_id": str(source_id)}


@router.get("/{source_id}/records", response_model=PaginatedRecordsResponse)
def list_source_records(
    source_id: uuid.UUID,
    record_type: str | None = None,
    year: int | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PaginatedRecordsResponse:
    src = db.get(DataSource, source_id)
    if src is None:
        raise NotFoundError("Data source not found.")
    require_workspace_access(db, src.workspace_id, user)

    filters = [ExtractedRecord.source_id == src.id]
    if record_type:
        filters.append(ExtractedRecord.record_type == record_type.strip().lower())
    if year is not None:
        filters.append(ExtractedRecord.record_year == year)

    total = db.execute(select(func.count(ExtractedRecord.id)).where(*filters)).scalar_one()
    items = (
        db.execute(
            select(ExtractedRecord)
            .where(*filters)
            .order_by(ExtractedRecord.record_date.asc().nulls_last(), ExtractedRecord.created_at.asc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        .scalars()
        .all()
    )
    return PaginatedRecordsResponse(
        items=[_serialize_record(r) for r in items],
        total=total,
        page=page,
        page_size=page_size,
    )
