"""File upload, processing status inspection, extracted records, and secure deletion routes."""

from __future__ import annotations

import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile, status
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user, require_workspace_access
from app.api.routes.sources import PaginatedRecordsResponse, _serialize_record
from app.core.config import Settings, get_settings
from app.core.exceptions import ConflictError, NotFoundError
from app.database.models import DataSource, ExtractedRecord, UploadedFile, User
from app.database.session import get_db
from app.services.extraction.parsers import extract_file
from app.services.extraction.validator import validate_upload
from app.services.normalisation.service import normalise_records
from app.services.storage.service import get_storage_backend

router = APIRouter(prefix="/uploads", tags=["uploads"])


class UploadedFileResponse(BaseModel):
    id: uuid.UUID
    workspace_id: uuid.UUID
    source_id: uuid.UUID
    original_filename: str
    safe_filename: str
    content_type: str
    extension: str
    size_bytes: int
    sha256_hash: str
    processing_status: str
    record_count: int
    skipped_count: int
    extraction_errors: list[str]
    extraction_warnings: list[str]
    is_private: bool
    is_synthetic: bool
    created_at: datetime
    updated_at: datetime


class PaginatedUploadsResponse(BaseModel):
    items: list[UploadedFileResponse]
    total: int
    page: int
    page_size: int


def _serialize_upload(uf: UploadedFile) -> UploadedFileResponse:
    return UploadedFileResponse(
        id=uf.id,
        workspace_id=uf.workspace_id,
        source_id=uf.source_id,
        original_filename=uf.original_filename,
        safe_filename=uf.safe_filename,
        content_type=uf.content_type,
        extension=uf.extension,
        size_bytes=uf.size_bytes,
        sha256_hash=uf.sha256_hash,
        processing_status=uf.processing_status,
        record_count=uf.record_count,
        skipped_count=uf.skipped_count,
        extraction_errors=uf.extraction_errors or [],
        extraction_warnings=uf.extraction_warnings or [],
        is_private=uf.is_private,
        is_synthetic=uf.is_synthetic,
        created_at=uf.created_at,
        updated_at=uf.updated_at,
    )


def ingest_bytes_into_source(
    db: Session,
    *,
    workspace_id: uuid.UUID,
    source: DataSource,
    user_id: uuid.UUID | None,
    filename: str,
    content_type: str | None,
    data: bytes,
    is_private: bool = False,
    is_synthetic: bool = False,
    allow_duplicate_file: bool = False,
    settings: Settings | None = None,
) -> UploadedFile:
    """Shared ingestion pipeline used by both real HTTP uploads and synthetic demo seeding."""
    cfg = settings or get_settings()
    validated = validate_upload(
        filename=filename,
        content_type=content_type,
        data=data,
        max_size_bytes=cfg.max_upload_size_bytes,
    )

    if not allow_duplicate_file:
        dup = db.execute(
            select(UploadedFile).where(
                UploadedFile.workspace_id == workspace_id,
                UploadedFile.sha256_hash == validated.sha256_hash,
            )
        ).scalar_one_or_none()
        if dup is not None:
            raise ConflictError(
                f"This exact file has already been uploaded as '{dup.original_filename}'.",
                code="DUPLICATE_FILE",
                details={"existing_file_id": str(dup.id)},
            )

    file_id = uuid.uuid4()
    storage_key = f"workspaces/{workspace_id}/uploads/{file_id}/{validated.safe_filename}"
    storage = get_storage_backend(cfg)

    # Store original in private bucket first; clean up if DB persistence fails
    storage.upload_bytes(storage_key, validated.data, validated.content_type)
    try:
        uf = UploadedFile(
            id=file_id,
            workspace_id=workspace_id,
            source_id=source.id,
            uploaded_by_user_id=user_id,
            original_filename=validated.original_filename,
            safe_filename=validated.safe_filename,
            content_type=validated.content_type,
            extension=validated.extension,
            size_bytes=validated.size_bytes,
            sha256_hash=validated.sha256_hash,
            storage_bucket=storage.bucket,
            storage_key=storage_key,
            processing_status="processing",
            is_private=is_private,
            is_synthetic=is_synthetic,
        )
        db.add(uf)
        db.flush()

        # Extract & normalise
        extraction = extract_file(validated.extension, validated.data)
        existing_hashes = set(
            db.execute(
                select(ExtractedRecord.record_hash).where(ExtractedRecord.workspace_id == workspace_id)
            )
            .scalars()
            .all()
        )
        normalised, dup_records, norm_warnings = normalise_records(
            extraction.records,
            source_type=source.source_type,
            existing_hashes=existing_hashes,
        )

        warnings = list(extraction.warnings) + norm_warnings
        if dup_records > 0:
            warnings.append(f"Skipped {dup_records} duplicate record(s) already present in this workspace.")

        for item in normalised:
            db.add(
                ExtractedRecord(
                    workspace_id=workspace_id,
                    source_id=source.id,
                    uploaded_file_id=uf.id,
                    record_type=item.record_type,
                    record_date=item.record_date,
                    end_date=item.end_date,
                    record_year=item.record_year,
                    record_month=item.record_month,
                    title=item.title,
                    content=item.content,
                    numeric_value=item.numeric_value,
                    unit=item.unit,
                    currency=item.currency,
                    status=item.status,
                    category=item.category,
                    is_private=is_private,
                    attributes=item.attributes,
                    source_ref=item.source_ref,
                    record_hash=item.record_hash,
                    extraction_status=item.extraction_status,
                    is_synthetic=is_synthetic,
                )
            )

        uf.record_count = len(normalised)
        uf.skipped_count = extraction.skipped_count + dup_records
        uf.extraction_errors = list(extraction.errors)
        uf.extraction_warnings = warnings

        if extraction.errors and uf.record_count == 0:
            uf.processing_status = "failed"
        elif extraction.is_partial or extraction.errors or any(n.extraction_status != "valid" for n in normalised):
            uf.processing_status = "partial"
        else:
            uf.processing_status = "completed"

        db.commit()
        db.refresh(uf)
        return uf
    except Exception:
        db.rollback()
        try:
            storage.delete_object(storage_key)
        except Exception:
            pass
        raise


@router.post("", response_model=UploadedFileResponse, status_code=status.HTTP_201_CREATED)
async def upload_file(
    workspace_id: uuid.UUID = Form(...),
    source_id: uuid.UUID | None = Form(default=None),
    source_type: str = Form(default="mixed"),
    source_name: str | None = Form(default=None),
    is_private: bool = Form(default=False),
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> UploadedFileResponse:
    ws, _ = require_workspace_access(db, workspace_id, user)

    # Read up to limit + 1 bytes to reject oversized uploads without buffering unbounded RAM
    data = await file.read(settings.max_upload_size_bytes + 1)

    if source_id is not None:
        source = db.get(DataSource, source_id)
        if source is None or source.workspace_id != ws.id:
            raise NotFoundError("Target data source not found in this workspace.")
    else:
        source = DataSource(
            workspace_id=ws.id,
            created_by_user_id=user.id,
            name=(source_name or file.filename or "Uploaded Source").strip()[:160],
            source_type=source_type.strip().lower(),
            description="Created automatically from file upload.",
            is_synthetic=ws.is_synthetic,
        )
        db.add(source)
        db.flush()

    uf = ingest_bytes_into_source(
        db,
        workspace_id=ws.id,
        source=source,
        user_id=user.id,
        filename=file.filename or "upload",
        content_type=file.content_type,
        data=data,
        is_private=is_private,
        is_synthetic=ws.is_synthetic,
        settings=settings,
    )
    return _serialize_upload(uf)


@router.get("", response_model=PaginatedUploadsResponse)
def list_uploads(
    workspace_id: uuid.UUID,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PaginatedUploadsResponse:
    require_workspace_access(db, workspace_id, user)
    total = db.execute(
        select(func.count(UploadedFile.id)).where(UploadedFile.workspace_id == workspace_id)
    ).scalar_one()
    items = (
        db.execute(
            select(UploadedFile)
            .where(UploadedFile.workspace_id == workspace_id)
            .order_by(UploadedFile.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        .scalars()
        .all()
    )
    return PaginatedUploadsResponse(
        items=[_serialize_upload(u) for u in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{file_id}", response_model=UploadedFileResponse)
def get_upload(
    file_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UploadedFileResponse:
    uf = db.get(UploadedFile, file_id)
    if uf is None:
        raise NotFoundError("Uploaded file not found.")
    require_workspace_access(db, uf.workspace_id, user)
    return _serialize_upload(uf)


@router.get("/{file_id}/records", response_model=PaginatedRecordsResponse)
def list_upload_records(
    file_id: uuid.UUID,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PaginatedRecordsResponse:
    uf = db.get(UploadedFile, file_id)
    if uf is None:
        raise NotFoundError("Uploaded file not found.")
    require_workspace_access(db, uf.workspace_id, user)

    total = db.execute(
        select(func.count(ExtractedRecord.id)).where(ExtractedRecord.uploaded_file_id == uf.id)
    ).scalar_one()
    items = (
        db.execute(
            select(ExtractedRecord)
            .where(ExtractedRecord.uploaded_file_id == uf.id)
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


@router.delete("/{file_id}", status_code=status.HTTP_200_OK)
def delete_upload(
    file_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    uf = db.get(UploadedFile, file_id)
    if uf is None:
        raise NotFoundError("Uploaded file not found.")
    require_workspace_access(db, uf.workspace_id, user)
    storage_key = uf.storage_key
    db.delete(uf)
    db.commit()

    storage = get_storage_backend()
    try:
        storage.delete_object(storage_key)
    except Exception:
        pass
    return {"status": "deleted", "file_id": str(file_id)}
