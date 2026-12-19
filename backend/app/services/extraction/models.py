"""Data structures and allowlists for file validation and extraction."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

ALLOWED_EXTENSIONS: dict[str, set[str]] = {
    ".csv": {"text/csv", "application/csv", "text/plain", "application/vnd.ms-excel", "application/octet-stream"},
    ".xlsx": {
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "application/zip",
        "application/octet-stream",
    },
    ".pdf": {"application/pdf", "application/octet-stream"},
    ".docx": {
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "application/zip",
        "application/octet-stream",
    },
    ".txt": {"text/plain", "application/octet-stream"},
    ".md": {"text/markdown", "text/x-markdown", "text/plain", "application/octet-stream"},
    ".ics": {"text/calendar", "text/plain", "application/octet-stream"},
}

CANONICAL_CONTENT_TYPES: dict[str, str] = {
    ".csv": "text/csv",
    ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    ".pdf": "application/pdf",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".txt": "text/plain",
    ".md": "text/markdown",
    ".ics": "text/calendar",
}


@dataclass
class ValidatedUpload:
    original_filename: str
    safe_filename: str
    extension: str
    content_type: str
    size_bytes: int
    sha256_hash: str
    data: bytes


@dataclass
class RawRecord:
    """Raw extracted record prior to normalisation."""

    source_ref: str
    fields: dict[str, Any] = field(default_factory=dict)
    raw_text: str = ""
    hint_record_type: str | None = None


@dataclass
class ExtractionResult:
    records: list[RawRecord] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    skipped_count: int = 0
    is_partial: bool = False
