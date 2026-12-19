"""Lightweight parsers for CSV, XLSX, PDF (selectable text), DOCX, TXT, MD, and ICS."""

from __future__ import annotations

import csv
import io
import re
from typing import Any

from docx import Document as DocxDocument
from icalendar import Calendar
from openpyxl import load_workbook
from pypdf import PdfReader

from app.core.security import strip_control_chars
from app.services.extraction.models import ExtractionResult, RawRecord

_MAX_ROWS_PER_FILE = 10_000
_DATE_LINE_RE = re.compile(
    r"^\s*(?:[#*\-\s]*)(?:date\s*:\s*)?(\d{4}-\d{2}-\d{2}|\d{2}/\d{2}/\d{4})\b[:\-\s]*(.*)$",
    re.IGNORECASE,
)


def _decode_text(data: bytes) -> tuple[str, list[str]]:
    warnings: list[str] = []
    for enc in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
        try:
            text = data.decode(enc)
            if enc not in ("utf-8-sig", "utf-8"):
                warnings.append(f"Decoded text using fallback encoding '{enc}'.")
            return strip_control_chars(text), warnings
        except UnicodeDecodeError:
            continue
    return strip_control_chars(data.decode("utf-8", errors="replace")), [
        "Text contained undecodable byte sequences; replacement characters were used."
    ]


def parse_csv(data: bytes) -> ExtractionResult:
    result = ExtractionResult()
    text, enc_warnings = _decode_text(data)
    result.warnings.extend(enc_warnings)
    if not text.strip():
        result.warnings.append("CSV file contains no readable rows.")
        return result

    try:
        sample = text[:4096]
        try:
            dialect = csv.Sniffer().sniff(sample, delimiters=",;\t|")
        except csv.Error:
            dialect = csv.excel
        reader = csv.DictReader(io.StringIO(text), dialect=dialect)
        if not reader.fieldnames or all(not (f or "").strip() for f in reader.fieldnames):
            result.errors.append("CSV file is missing valid column headers.")
            return result

        for idx, row in enumerate(reader, start=2):
            if idx > _MAX_ROWS_PER_FILE + 1:
                result.warnings.append(f"Stopped after {_MAX_ROWS_PER_FILE} rows (safety limit).")
                result.is_partial = True
                break
            cleaned: dict[str, Any] = {}
            for k, v in row.items():
                if k is None:
                    continue
                key = strip_control_chars(str(k)).strip()
                if not key:
                    continue
                val = strip_control_chars(str(v)).strip() if v is not None else ""
                cleaned[key] = val
            if not any(cleaned.values()):
                result.skipped_count += 1
                continue
            result.records.append(RawRecord(source_ref=f"row:{idx}", fields=cleaned))
    except Exception as exc:
        result.errors.append(f"CSV parsing error: {type(exc).__name__}: {exc}")
        if result.records:
            result.is_partial = True
    return result


def parse_xlsx(data: bytes) -> ExtractionResult:
    result = ExtractionResult()
    wb = None
    try:
        wb = load_workbook(io.BytesIO(data), read_only=True, data_only=True)
        total_emitted = 0
        for sheet_name in wb.sheetnames:
            ws = wb[sheet_name]
            rows_iter = ws.iter_rows(values_only=True)
            header_row = next(rows_iter, None)
            if not header_row:
                result.warnings.append(f"Sheet '{sheet_name}' is empty and was skipped.")
                continue
            headers = [
                strip_control_chars(str(h)).strip() if h is not None else f"col_{i+1}"
                for i, h in enumerate(header_row)
            ]
            if not any(h and not h.startswith("col_") for h in headers):
                result.warnings.append(f"Sheet '{sheet_name}' has no recognizable headers; skipped.")
                continue

            for row_idx, row in enumerate(rows_iter, start=2):
                if total_emitted >= _MAX_ROWS_PER_FILE:
                    result.warnings.append(f"Stopped after {_MAX_ROWS_PER_FILE} rows (safety limit).")
                    result.is_partial = True
                    break
                if row is None or not any(cell is not None and str(cell).strip() != "" for cell in row):
                    result.skipped_count += 1
                    continue
                fields: dict[str, Any] = {}
                for h, cell in zip(headers, row):
                    if cell is None:
                        fields[h] = ""
                    elif hasattr(cell, "isoformat"):
                        fields[h] = cell.isoformat()
                    else:
                        fields[h] = strip_control_chars(str(cell)).strip()
                result.records.append(
                    RawRecord(source_ref=f"sheet:{sheet_name}!row:{row_idx}", fields=fields)
                )
                total_emitted += 1
            if total_emitted >= _MAX_ROWS_PER_FILE:
                break
    except Exception as exc:
        result.errors.append(f"XLSX parsing error: {type(exc).__name__}: {exc}")
        if result.records:
            result.is_partial = True
    finally:
        if wb is not None:
            wb.close()
    return result


def parse_pdf(data: bytes) -> ExtractionResult:
    """Extract selectable text from PDFs. Scanned image-only PDFs are reported honestly (no OCR)."""
    result = ExtractionResult()
    try:
        reader = PdfReader(io.BytesIO(data))
        if getattr(reader, "is_encrypted", False):
            result.errors.append("PDF is encrypted and cannot be extracted without decryption.")
            return result
        empty_pages = 0
        for page_num, page in enumerate(reader.pages, start=1):
            try:
                text = strip_control_chars(page.extract_text() or "").strip()
            except Exception as exc:
                result.warnings.append(f"Failed to read page {page_num}: {type(exc).__name__}.")
                result.is_partial = True
                continue
            if not text:
                empty_pages += 1
                continue
            chunks = _split_text_into_entries(text, ref_prefix=f"page:{page_num}")
            result.records.extend(chunks)

        if not result.records:
            result.errors.append(
                "No selectable text could be extracted from this PDF. Scanned/image-only PDF OCR is out of scope for v1."
            )
        elif empty_pages > 0:
            result.warnings.append(
                f"{empty_pages} page(s) contained no selectable text and were skipped (OCR is not enabled)."
            )
            result.is_partial = True
    except Exception as exc:
        result.errors.append(f"PDF parsing error: {type(exc).__name__}: {exc}")
        if result.records:
            result.is_partial = True
    return result


def parse_docx(data: bytes) -> ExtractionResult:
    result = ExtractionResult()
    try:
        doc = DocxDocument(io.BytesIO(data))
        paragraphs = [strip_control_chars(p.text).strip() for p in doc.paragraphs if p.text.strip()]
        if paragraphs:
            joined = "\n\n".join(paragraphs)
            result.records.extend(_split_text_into_entries(joined, ref_prefix="docx"))

        # Also extract structured tables if present
        for t_idx, table in enumerate(doc.tables, start=1):
            rows = table.rows
            if len(rows) < 2:
                continue
            headers = [strip_control_chars(cell.text).strip() or f"col_{i+1}" for i, cell in enumerate(rows[0].cells)]
            for r_idx, row in enumerate(rows[1:], start=2):
                vals = [strip_control_chars(cell.text).strip() for cell in row.cells]
                if not any(vals):
                    result.skipped_count += 1
                    continue
                fields = dict(zip(headers, vals))
                result.records.append(RawRecord(source_ref=f"table:{t_idx}!row:{r_idx}", fields=fields))

        if not result.records:
            result.warnings.append("DOCX document contained no extractable paragraphs or table rows.")
    except Exception as exc:
        result.errors.append(f"DOCX parsing error: {type(exc).__name__}: {exc}")
        if result.records:
            result.is_partial = True
    return result


def parse_text_or_markdown(data: bytes) -> ExtractionResult:
    result = ExtractionResult()
    text, enc_warnings = _decode_text(data)
    result.warnings.extend(enc_warnings)
    if not text.strip():
        result.warnings.append("Text file is empty.")
        return result
    result.records.extend(_split_text_into_entries(text, ref_prefix="section"))
    return result


def parse_ics(data: bytes) -> ExtractionResult:
    result = ExtractionResult()
    try:
        cal = Calendar.from_ical(data)
        idx = 0
        for component in cal.walk():
            if component.name != "VEVENT":
                continue
            idx += 1
            if idx > _MAX_ROWS_PER_FILE:
                result.warnings.append(f"Stopped after {_MAX_ROWS_PER_FILE} events (safety limit).")
                result.is_partial = True
                break
            summary = strip_control_chars(str(component.get("SUMMARY", ""))).strip()
            description = strip_control_chars(str(component.get("DESCRIPTION", ""))).strip()
            location = strip_control_chars(str(component.get("LOCATION", ""))).strip()
            status = strip_control_chars(str(component.get("STATUS", ""))).strip()
            categories_raw = component.get("CATEGORIES")
            categories = ""
            if categories_raw is not None:
                if hasattr(categories_raw, "cats"):
                    categories = ", ".join(str(c) for c in categories_raw.cats)
                else:
                    categories = str(categories_raw)
            uid = strip_control_chars(str(component.get("UID", f"event-{idx}"))).strip()
            dtstart = component.get("DTSTART")
            dtend = component.get("DTEND")
            start_str = dtstart.dt.isoformat() if dtstart is not None else ""
            end_str = dtend.dt.isoformat() if dtend is not None else ""

            if not summary and not description and not start_str:
                result.skipped_count += 1
                continue

            result.records.append(
                RawRecord(
                    source_ref=f"vevent:{uid}",
                    hint_record_type="calendar_event",
                    fields={
                        "title": summary or "Untitled event",
                        "date": start_str,
                        "end_date": end_str,
                        "content": description,
                        "category": categories or None,
                        "status": status or None,
                        "location": location or None,
                        "uid": uid,
                    },
                )
            )
        if idx == 0:
            result.warnings.append("ICS file contained no VEVENT entries.")
    except Exception as exc:
        result.errors.append(f"ICS parsing error: {type(exc).__name__}: {exc}")
        if result.records:
            result.is_partial = True
    return result


def _split_text_into_entries(text: str, *, ref_prefix: str) -> list[RawRecord]:
    """Split prose/markdown into dated sections or paragraphs while preserving source references."""
    lines = text.splitlines()
    entries: list[RawRecord] = []
    current_date: str | None = None
    current_title = ""
    current_lines: list[str] = []
    section_idx = 0

    def flush() -> None:
        nonlocal section_idx, current_date, current_title, current_lines
        body = "\n".join(current_lines).strip()
        if not body and not current_title:
            return
        section_idx += 1
        entries.append(
            RawRecord(
                source_ref=f"{ref_prefix}:{section_idx}",
                hint_record_type="journal_entry",
                raw_text=body,
                fields={
                    "date": current_date or "",
                    "title": current_title or (body.splitlines()[0][:120] if body else "Entry"),
                    "content": body,
                },
            )
        )
        current_date = None
        current_title = ""
        current_lines = []

    for line in lines:
        stripped = line.strip()
        if not stripped:
            if current_lines and current_date is None and len("\n".join(current_lines)) > 400:
                flush()
            elif current_lines:
                current_lines.append("")
            continue
        match = _DATE_LINE_RE.match(stripped)
        if match and (stripped.startswith("#") or stripped.lower().startswith("date:") or len(stripped) <= 140):
            if current_lines or current_title or current_date:
                flush()
            current_date = match.group(1)
            current_title = match.group(2).strip(" -:#")
            if current_title:
                current_lines.append(current_title)
        elif stripped.startswith("## ") or stripped.startswith("# "):
            if current_lines or current_title or current_date:
                flush()
            heading = stripped.lstrip("# ").strip()
            hmatch = _DATE_LINE_RE.match(heading)
            if hmatch:
                current_date = hmatch.group(1)
                current_title = hmatch.group(2).strip(" -:")
            else:
                current_title = heading
        else:
            current_lines.append(stripped)

    flush()
    return entries


def extract_file(extension: str, data: bytes) -> ExtractionResult:
    ext = extension.lower()
    if ext == ".csv":
        return parse_csv(data)
    if ext == ".xlsx":
        return parse_xlsx(data)
    if ext == ".pdf":
        return parse_pdf(data)
    if ext == ".docx":
        return parse_docx(data)
    if ext in {".txt", ".md"}:
        return parse_text_or_markdown(data)
    if ext == ".ics":
        return parse_ics(data)
    res = ExtractionResult()
    res.errors.append(f"No extractor available for extension '{ext}'.")
    return res
