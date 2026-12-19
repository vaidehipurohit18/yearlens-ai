"""Data ingestion, uploaded files, and normalised extracted record ORM models."""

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
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import GUID, Base, TimestampMixin, new_uuid, utcnow


class DataSource(TimestampMixin, Base):
    __tablename__ = "data_sources"

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=new_uuid)
    workspace_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("workspaces.id", ondelete="CASCADE"), index=True, nullable=False
    )
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    source_type: Mapped[str] = mapped_column(String(48), default="mixed", nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    files: Mapped[list["UploadedFile"]] = relationship(
        back_populates="source", cascade="all, delete-orphan"
    )
    records: Mapped[list["ExtractedRecord"]] = relationship(
        back_populates="source", cascade="all, delete-orphan"
    )


class UploadedFile(TimestampMixin, Base):
    __tablename__ = "uploaded_files"
    __table_args__ = (
        Index("ix_uploaded_files_ws_sha256", "workspace_id", "sha256_hash"),
    )

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=new_uuid)
    workspace_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("workspaces.id", ondelete="CASCADE"), index=True, nullable=False
    )
    source_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("data_sources.id", ondelete="CASCADE"), index=True, nullable=False
    )
    uploaded_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        GUID(), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    safe_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    content_type: Mapped[str] = mapped_column(String(128), nullable=False)
    extension: Mapped[str] = mapped_column(String(16), nullable=False)
    size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    sha256_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    storage_bucket: Mapped[str] = mapped_column(String(128), nullable=False)
    storage_key: Mapped[str] = mapped_column(String(512), nullable=False)
    processing_status: Mapped[str] = mapped_column(String(32), default="pending", nullable=False)
    record_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    skipped_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    extraction_errors: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    extraction_warnings: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    is_private: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    source: Mapped["DataSource"] = relationship(back_populates="files")
    records: Mapped[list["ExtractedRecord"]] = relationship(
        back_populates="uploaded_file", cascade="all, delete-orphan"
    )


class ExtractedRecord(Base):
    __tablename__ = "extracted_records"
    __table_args__ = (
        Index("ix_extracted_records_ws_year_month", "workspace_id", "record_year", "record_month"),
        Index("ix_extracted_records_ws_type", "workspace_id", "record_type"),
        Index("ix_extracted_records_ws_hash", "workspace_id", "record_hash"),
    )

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=new_uuid)
    workspace_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("workspaces.id", ondelete="CASCADE"), index=True, nullable=False
    )
    source_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("data_sources.id", ondelete="CASCADE"), index=True, nullable=False
    )
    uploaded_file_id: Mapped[uuid.UUID | None] = mapped_column(
        GUID(), ForeignKey("uploaded_files.id", ondelete="CASCADE"), index=True, nullable=True
    )
    record_type: Mapped[str] = mapped_column(String(48), nullable=False)
    record_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    end_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    record_year: Mapped[int | None] = mapped_column(Integer, nullable=True)
    record_month: Mapped[int | None] = mapped_column(Integer, nullable=True)
    title: Mapped[str] = mapped_column(String(300), nullable=False, default="")
    content: Mapped[str] = mapped_column(Text, nullable=False, default="")
    numeric_value: Mapped[float | None] = mapped_column(Float, nullable=True)
    unit: Mapped[str | None] = mapped_column(String(48), nullable=True)
    currency: Mapped[str | None] = mapped_column(String(12), nullable=True)
    status: Mapped[str | None] = mapped_column(String(48), nullable=True)
    category: Mapped[str | None] = mapped_column(String(120), nullable=True)
    is_private: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    attributes: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    source_ref: Mapped[str] = mapped_column(String(255), nullable=False, default="")
    record_hash: Mapped[str] = mapped_column(String(64), nullable=False, default="")
    extraction_status: Mapped[str] = mapped_column(String(32), default="valid", nullable=False)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    source: Mapped["DataSource"] = relationship(back_populates="records")
    uploaded_file: Mapped["UploadedFile | None"] = relationship(back_populates="records")
