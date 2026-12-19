"""File extension, MIME, size, signature/magic-byte, and filename validation."""

from __future__ import annotations

import io
import zipfile
from pathlib import Path

from app.core.exceptions import ValidationError
from app.core.security import sanitize_filename, sha256_bytes
from app.services.extraction.models import (
    ALLOWED_EXTENSIONS,
    CANONICAL_CONTENT_TYPES,
    ValidatedUpload,
)


def _validate_zip_office_file(data: bytes, extension: str) -> None:
    if not data.startswith(b"PK\x03\x04"):
        raise ValidationError(
            f"File content does not match a valid {extension.upper()} archive.",
            code="INVALID_FILE_SIGNATURE",
        )
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            names = set(zf.namelist())
            # Guard against zip bombs via uncompressed total size check
            total_uncompressed = sum(info.file_size for info in zf.infolist())
            if total_uncompressed > 50 * 1024 * 1024:
                raise ValidationError(
                    "Uploaded archive expands beyond the permitted safety limit.",
                    code="ARCHIVE_TOO_LARGE",
                )
            if extension == ".xlsx" and not any(n.startswith("xl/") for n in names):
                raise ValidationError("Invalid XLSX workbook structure.", code="INVALID_FILE_SIGNATURE")
            if extension == ".docx" and not any(n.startswith("word/") for n in names):
                raise ValidationError("Invalid DOCX document structure.", code="INVALID_FILE_SIGNATURE")
    except zipfile.BadZipFile as exc:
        raise ValidationError(
            f"File is corrupted or not a valid {extension.upper()} document.",
            code="INVALID_FILE_SIGNATURE",
        ) from exc


def validate_upload(
    *,
    filename: str,
    content_type: str | None,
    data: bytes,
    max_size_bytes: int,
) -> ValidatedUpload:
    if not filename or not filename.strip():
        raise ValidationError("Uploaded filename is missing.", code="INVALID_FILENAME")

    safe_name = sanitize_filename(filename)
    ext = Path(safe_name).suffix.lower()

    if ext not in ALLOWED_EXTENSIONS:
        allowed = ", ".join(sorted(ALLOWED_EXTENSIONS.keys()))
        raise ValidationError(
            f"Unsupported file extension '{ext or '(none)'}'. Supported formats: {allowed}.",
            code="UNSUPPORTED_FILE_TYPE",
        )

    size_bytes = len(data)
    if size_bytes == 0:
        raise ValidationError("Uploaded file is empty.", code="EMPTY_FILE")
    if size_bytes > max_size_bytes:
        raise ValidationError(
            f"File exceeds maximum allowed size of {max_size_bytes // (1024 * 1024)} MB.",
            code="FILE_TOO_LARGE",
        )

    normalized_mime = (content_type or "application/octet-stream").split(";")[0].strip().lower()
    if normalized_mime not in ALLOWED_EXTENSIONS[ext]:
        raise ValidationError(
            f"Content type '{normalized_mime}' is not allowed for {ext} files.",
            code="INVALID_MIME_TYPE",
        )

    # Content signature checks
    if ext == ".pdf":
        if not data.lstrip()[:1024].startswith(b"%PDF-") and b"%PDF-" not in data[:1024]:
            raise ValidationError("File content does not have a valid PDF signature.", code="INVALID_FILE_SIGNATURE")
    elif ext in {".xlsx", ".docx"}:
        _validate_zip_office_file(data, ext)
    else:
        # Text-based formats must not contain null bytes (basic binary disguise check)
        if b"\x00" in data[:8192]:
            raise ValidationError(
                f"Binary content is not allowed in {ext} text files.",
                code="INVALID_FILE_SIGNATURE",
            )

    return ValidatedUpload(
        original_filename=Path(filename.replace("\\", "/")).name[:255],
        safe_filename=safe_name,
        extension=ext,
        content_type=CANONICAL_CONTENT_TYPES[ext],
        size_bytes=size_bytes,
        sha256_hash=sha256_bytes(data),
        data=data,
    )
