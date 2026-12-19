"""Evidence resolution and deterministic confidence scoring rules (never LLM-invented)."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from typing import Any

from sqlalchemy.orm import Session

from app.database.models import ExtractedRecord
from app.database.repositories.common import validate_accessible_records

VALID_CLASSIFICATIONS = frozenset({"FACT", "INTERPRETATION", "HYPOTHESIS", "INSUFFICIENT_EVIDENCE"})


@dataclass
class ConfidenceAssessment:
    level: str  # high | medium | low | insufficient
    score: float  # 0.0..1.0
    rationale: dict[str, Any]


def compute_deterministic_confidence(
    *,
    classification: str,
    evidence_records: list[ExtractedRecord],
    months_with_data_count: int,
    expected_sample_target: int = 5,
) -> ConfidenceAssessment:
    """
    Documented deterministic confidence scoring:
      - sample_size_score (0.00..0.35): min(1, len(evidence)/expected_sample_target) * 0.35
      - coverage_score    (0.00..0.25): min(1, months_with_data_count/12) * 0.25
      - diversity_score   (0.00..0.20): min(1, distinct_sources/3) * 0.20
      - quality_score     (0.00..0.20): fraction of evidence records with extraction_status == 'valid' * 0.20
    Caps:
      - INSUFFICIENT_EVIDENCE or 0 valid evidence records -> level='insufficient', score<=0.20
      - HYPOTHESIS -> capped at 0.65 (max 'medium')
    """
    cls = classification.upper() if classification else "INSUFFICIENT_EVIDENCE"
    n = len(evidence_records)
    distinct_sources = len({r.source_id for r in evidence_records})
    valid_count = sum(1 for r in evidence_records if r.extraction_status == "valid")

    if cls == "INSUFFICIENT_EVIDENCE" or n == 0:
        score = round(min(0.20, (months_with_data_count / 12.0) * 0.15), 3)
        return ConfidenceAssessment(
            level="insufficient",
            score=score,
            rationale={
                "sample_size": n,
                "distinct_sources": distinct_sources,
                "months_with_data": months_with_data_count,
                "valid_record_ratio": 0.0,
                "rule": "INSUFFICIENT_EVIDENCE or zero verified supporting records.",
            },
        )

    sample_score = min(1.0, n / max(1, expected_sample_target)) * 0.35
    coverage_score = min(1.0, months_with_data_count / 12.0) * 0.25
    diversity_score = min(1.0, distinct_sources / 3.0) * 0.20
    quality_ratio = valid_count / n
    quality_score = quality_ratio * 0.20

    raw_score = sample_score + coverage_score + diversity_score + quality_score
    if cls == "HYPOTHESIS":
        raw_score = min(raw_score, 0.65)
    score = round(max(0.0, min(1.0, raw_score)), 3)

    if score >= 0.75:
        level = "high"
    elif score >= 0.50:
        level = "medium"
    elif score >= 0.25:
        level = "low"
    else:
        level = "insufficient"

    return ConfidenceAssessment(
        level=level,
        score=score,
        rationale={
            "sample_size": n,
            "sample_size_component": round(sample_score, 3),
            "months_with_data": months_with_data_count,
            "coverage_component": round(coverage_score, 3),
            "distinct_sources": distinct_sources,
            "diversity_component": round(diversity_score, 3),
            "valid_record_ratio": round(quality_ratio, 3),
            "quality_component": round(quality_score, 3),
            "cap_applied": "hypothesis_cap_0.65" if cls == "HYPOTHESIS" else None,
        },
    )


def resolve_and_filter_evidence_ids(
    db: Session,
    *,
    workspace_id: uuid.UUID,
    candidate_ids: list[str],
) -> tuple[list[ExtractedRecord], list[str]]:
    """
    Validate raw string IDs strictly against workspace-owned ExtractedRecords.
    Returns (verified_records, rejected_id_strings). Never fabricates IDs.
    """
    parsed_uuids: list[uuid.UUID] = []
    rejected: list[str] = []
    seen_str: set[str] = set()

    for raw in candidate_ids:
        s = str(raw).strip()
        if not s or s in seen_str:
            continue
        seen_str.add(s)
        try:
            parsed_uuids.append(uuid.UUID(s))
        except ValueError:
            rejected.append(s)

    valid_map = validate_accessible_records(db, workspace_id, parsed_uuids)
    verified_records: list[ExtractedRecord] = []
    for uid in parsed_uuids:
        rec = valid_map.get(uid)
        if rec is not None:
            verified_records.append(rec)
        else:
            rejected.append(str(uid))

    return verified_records, rejected
