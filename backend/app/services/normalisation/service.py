"""Normalisation service converting raw extracted records into a consistent internal schema."""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from typing import Any

from dateutil import parser as date_parser

from app.services.extraction.models import RawRecord

VALID_RECORD_TYPES = frozenset(
    {
        "journal_entry",
        "calendar_event",
        "project_milestone",
        "activity",
        "expense",
        "goal",
        "habit",
        "achievement",
        "reflection",
    }
)

_SOURCE_TYPE_TO_RECORD_TYPE: dict[str, str] = {
    "journal": "journal_entry",
    "journals": "journal_entry",
    "calendar": "calendar_event",
    "events": "calendar_event",
    "expenses": "expense",
    "expense": "expense",
    "finance": "expense",
    "projects": "project_milestone",
    "project": "project_milestone",
    "milestones": "project_milestone",
    "goals": "goal",
    "goal": "goal",
    "habits": "habit",
    "habit": "habit",
    "activities": "activity",
    "activity": "activity",
    "achievements": "achievement",
    "achievement": "achievement",
    "reflections": "reflection",
    "reflection": "reflection",
}

_DATE_KEYS = (
    "date",
    "record_date",
    "entry_date",
    "event_date",
    "start_date",
    "start",
    "dtstart",
    "timestamp",
    "created",
    "target_date",
    "due_date",
    "completed_date",
)
_END_DATE_KEYS = ("end_date", "end", "dtend", "finish_date", "completed_at")
_TYPE_KEYS = ("record_type", "type", "entry_type", "kind")
_TITLE_KEYS = ("title", "name", "summary", "goal", "milestone", "activity", "item", "merchant", "description_short")
_CONTENT_KEYS = ("content", "description", "notes", "note", "body", "text", "reflection", "details", "outcome")
_NUMERIC_KEYS = ("amount", "numeric_value", "value", "cost", "price", "total", "hours", "duration", "minutes", "count")
_CURRENCY_KEYS = ("currency", "curr")
_UNIT_KEYS = ("unit", "units")
_STATUS_KEYS = ("status", "state", "completion_status", "progress_status")
_CATEGORY_KEYS = ("category", "tag", "tags", "group", "project", "area", "domain")

_CURRENCY_SYMBOL_MAP = {"$": "USD", "€": "EUR", "£": "GBP", "₹": "INR", "¥": "JPY"}
_NUM_CLEAN_RE = re.compile(r"[^\d.\-+]")


@dataclass
class NormalisedRecordData:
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
    attributes: dict[str, Any]
    source_ref: str
    record_hash: str
    extraction_status: str  # valid | partial | missing_date
    warnings: list[str] = field(default_factory=list)


def _lookup(fields_lc: dict[str, Any], candidates: tuple[str, ...]) -> tuple[str | None, Any]:
    for key in candidates:
        if key in fields_lc and fields_lc[key] not in (None, ""):
            return key, fields_lc[key]
    return None, None


def parse_flexible_date(raw: Any) -> tuple[date | None, str | None]:
    """Parse mixed date/datetime strings safely; return (date_or_None, timezone_note_or_None)."""
    if raw is None:
        return None, None
    if isinstance(raw, datetime):
        if raw.tzinfo is not None:
            utc_dt = raw.astimezone(timezone.utc)
            return utc_dt.date(), str(raw.tzinfo)
        return raw.date(), None
    if isinstance(raw, date):
        return raw, None
    s = str(raw).strip()
    if not s:
        return None, None
    try:
        # Handle ISO dates cleanly first
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", s):
            return date.fromisoformat(s), None
        dt = date_parser.parse(s, fuzzy=False)
        tz_note = None
        if dt.tzinfo is not None:
            tz_note = str(dt.tzinfo)
            dt = dt.astimezone(timezone.utc)
        # Guard against wildly invalid parsed years
        if dt.year < 1970 or dt.year > 2100:
            return None, None
        return dt.date(), tz_note
    except (ValueError, OverflowError, TypeError):
        return None, None


def parse_numeric_and_currency(raw: Any) -> tuple[float | None, str | None, bool]:
    """Return (float_or_None, detected_currency_or_None, was_invalid). Never coerces missing to 0."""
    if raw is None:
        return None, None, False
    if isinstance(raw, bool):
        return None, None, True
    if isinstance(raw, (int, float)):
        return float(raw), None, False
    s = str(raw).strip()
    if not s or s.lower() in {"n/a", "na", "null", "none", "-", "unknown"}:
        return None, None, False

    currency = None
    for sym, code in _CURRENCY_SYMBOL_MAP.items():
        if sym in s:
            currency = code
            break
    # Check 3-letter leading/trailing currency code
    code_match = re.search(r"\b(USD|EUR|GBP|INR|JPY|CAD|AUD)\b", s.upper())
    if code_match and not currency:
        currency = code_match.group(1)

    cleaned = _NUM_CLEAN_RE.sub("", s.replace(",", ""))
    if not cleaned or cleaned in {"-", "+", "."}:
        return None, currency, True
    try:
        return float(cleaned), currency, False
    except ValueError:
        return None, currency, True


def _normalize_record_type(raw_type: str | None, hint_type: str | None, source_type: str, fields_lc: dict[str, Any]) -> str:
    for candidate in (raw_type, hint_type):
        if candidate:
            c = str(candidate).strip().lower().replace(" ", "_").replace("-", "_")
            if c in VALID_RECORD_TYPES:
                return c
            if c in _SOURCE_TYPE_TO_RECORD_TYPE:
                return _SOURCE_TYPE_TO_RECORD_TYPE[c]
    # Infer from column names when source is mixed
    if any(k in fields_lc for k in ("amount", "cost", "price", "merchant")):
        return "expense"
    if any(k in fields_lc for k in ("goal", "target_date", "postponed_count")):
        return "goal"
    if any(k in fields_lc for k in ("milestone", "project")):
        return "project_milestone"
    if source_type.lower() in _SOURCE_TYPE_TO_RECORD_TYPE:
        return _SOURCE_TYPE_TO_RECORD_TYPE[source_type.lower()]
    return "activity"


def _compute_record_hash(
    record_type: str,
    record_date: date | None,
    title: str,
    content: str,
    numeric_value: float | None,
    source_ref: str,
) -> str:
    payload = "|".join(
        [
            record_type,
            record_date.isoformat() if record_date else "",
            title.strip().lower(),
            content.strip().lower()[:500],
            "" if numeric_value is None else f"{numeric_value:.4f}",
            source_ref,
        ]
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def normalise_records(
    raw_records: list[RawRecord],
    *,
    source_type: str = "mixed",
    existing_hashes: set[str] | None = None,
) -> tuple[list[NormalisedRecordData], int, list[str]]:
    """Normalise raw extracted records, skip exact duplicates, and preserve warnings/attribution."""
    seen_hashes = set(existing_hashes or set())
    normalised: list[NormalisedRecordData] = []
    duplicate_count = 0
    warnings: list[str] = []

    for raw in raw_records:
        fields_lc = {str(k).strip().lower().replace(" ", "_").replace("-", "_"): v for k, v in raw.fields.items()}
        rec_warnings: list[str] = []

        _, raw_type = _lookup(fields_lc, _TYPE_KEYS)
        record_type = _normalize_record_type(raw_type, raw.hint_record_type, source_type, fields_lc)

        date_key, raw_date = _lookup(fields_lc, _DATE_KEYS)
        record_date, start_tz = parse_flexible_date(raw_date)
        if raw_date and record_date is None:
            rec_warnings.append(f"{raw.source_ref}: unrecognized date '{raw_date}' preserved as missing_date.")

        end_key, raw_end = _lookup(fields_lc, _END_DATE_KEYS)
        end_date, _ = parse_flexible_date(raw_end)

        title_key, raw_title = _lookup(fields_lc, _TITLE_KEYS)
        content_key, raw_content = _lookup(fields_lc, _CONTENT_KEYS)
        title = str(raw_title).strip()[:300] if raw_title is not None else ""
        content = str(raw_content).strip() if raw_content is not None else (raw.raw_text.strip() if raw.raw_text else "")
        if not title and content:
            title = content.splitlines()[0][:120]

        num_key, raw_num = _lookup(fields_lc, _NUMERIC_KEYS)
        numeric_value, detected_currency, num_invalid = parse_numeric_and_currency(raw_num)
        if num_invalid:
            rec_warnings.append(f"{raw.source_ref}: invalid numeric value '{raw_num}' left as null (not coerced to 0).")

        curr_key, raw_curr = _lookup(fields_lc, _CURRENCY_KEYS)
        currency = str(raw_curr).strip().upper()[:12] if raw_curr else detected_currency

        unit_key, raw_unit = _lookup(fields_lc, _UNIT_KEYS)
        unit = str(raw_unit).strip()[:48] if raw_unit else None
        if not unit and num_key in {"hours", "minutes"}:
            unit = num_key

        status_key, raw_status = _lookup(fields_lc, _STATUS_KEYS)
        status = str(raw_status).strip().lower()[:48] if raw_status else None

        cat_key, raw_cat = _lookup(fields_lc, _CATEGORY_KEYS)
        category = str(raw_cat).strip()[:120] if raw_cat else None

        # Preserve remaining structured attributes faithfully
        consumed = {k for k in (date_key, end_key, title_key, content_key, num_key, curr_key, unit_key, status_key, cat_key) if k}
        attributes: dict[str, Any] = {}
        for k, v in fields_lc.items():
            if k not in consumed and v not in (None, ""):
                attributes[k] = v
        if start_tz:
            attributes["original_timezone"] = start_tz
        if raw_date and record_date is None:
            attributes["raw_date_unparsed"] = str(raw_date)
        if num_invalid and raw_num is not None:
            attributes["raw_numeric_unparsed"] = str(raw_num)

        # Determine extraction status honestly
        if record_date is None:
            extraction_status = "missing_date"
        elif num_invalid:
            extraction_status = "partial"
        else:
            extraction_status = "valid"

        rec_hash = _compute_record_hash(record_type, record_date, title, content, numeric_value, raw.source_ref)
        if rec_hash in seen_hashes:
            duplicate_count += 1
            continue
        seen_hashes.add(rec_hash)

        warnings.extend(rec_warnings)
        normalised.append(
            NormalisedRecordData(
                record_type=record_type,
                record_date=record_date,
                end_date=end_date,
                record_year=record_date.year if record_date else None,
                record_month=record_date.month if record_date else None,
                title=title or f"{record_type.replace('_', ' ').title()} record",
                content=content,
                numeric_value=numeric_value,
                unit=unit,
                currency=currency,
                status=status,
                category=category,
                attributes=attributes,
                source_ref=raw.source_ref[:255],
                record_hash=rec_hash,
                extraction_status=extraction_status,
                warnings=rec_warnings,
            )
        )

    return normalised, duplicate_count, warnings
