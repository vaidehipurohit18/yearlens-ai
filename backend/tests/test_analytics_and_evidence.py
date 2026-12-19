"""Tests for deterministic analytics accuracy, missing vs zero, confidence scoring, and evidence resolution."""

from __future__ import annotations

import uuid
from datetime import date

from app.database.models import ExtractedRecord
from app.services.analytics.engine import compute_year_analytics
from app.services.evidence.service import compute_deterministic_confidence, resolve_and_filter_evidence_ids
from tests.conftest import auth_headers, register_user


def _rec(
    ws_id: uuid.UUID,
    src_id: uuid.UUID,
    rtype: str,
    d: date | None,
    title: str,
    *,
    numeric_value: float | None = None,
    currency: str | None = None,
    status: str | None = None,
    extraction_status: str = "valid",
) -> ExtractedRecord:
    return ExtractedRecord(
        id=uuid.uuid4(),
        workspace_id=ws_id,
        source_id=src_id,
        record_type=rtype,
        record_date=d,
        record_year=d.year if d else None,
        record_month=d.month if d else None,
        title=title,
        content=title,
        numeric_value=numeric_value,
        currency=currency,
        status=status,
        extraction_status=extraction_status,
        source_ref="test:1",
        record_hash=str(uuid.uuid4()),
    )


def test_deterministic_analytics_known_outcomes_and_missing_vs_zero():
    ws_id = uuid.uuid4()
    s1, s2 = uuid.uuid4(), uuid.uuid4()
    records = [
        _rec(ws_id, s1, "goal", date(2025, 1, 10), "Learn Rust", status="postponed"),
        _rec(ws_id, s1, "goal", date(2025, 3, 10), "Learn Rust", status="postponed"),
        _rec(ws_id, s1, "goal", date(2025, 2, 10), "Run 5K", status="completed"),
        _rec(ws_id, s2, "achievement", date(2025, 2, 12), "Finished 5K"),
        _rec(ws_id, s2, "expense", date(2025, 1, 15), "Books", numeric_value=40.0, currency="USD"),
        _rec(ws_id, s2, "expense", date(2025, 2, 15), "Shoes", numeric_value=110.0, currency="USD"),
        _rec(ws_id, s2, "expense", date(2025, 2, 20), "Missing amt", numeric_value=None, currency="USD", extraction_status="partial"),
        _rec(ws_id, s1, "journal_entry", None, "Undated note", extraction_status="missing_date"),
    ]
    out = compute_year_analytics(records, target_year=2025)
    s = out.summary

    assert s["total_records"] == 7
    assert s["undated_record_count"] == 1
    assert s["months_with_data"] == [1, 2, 3]
    assert len(s["missing_months"]) == 9
    assert s["achievement_count"] == 1
    assert s["goal_summary"]["total"] == 3
    assert s["goal_summary"]["completed"] == 1
    assert s["goal_summary"]["postponed"] == 2
    assert s["goal_summary"]["repeatedly_postponed_count"] == 1
    assert s["expense_summary"]["records_with_valid_amount"] == 2
    assert s["expense_summary"]["missing_amount_count"] == 1
    assert s["expense_summary"]["single_currency_total"] == 150.0

    # Month 4 has no data -> status must be no_data and expense_total MUST be None (not 0.0)
    apr = out.monthly[3]
    assert apr.month == 4
    assert apr.data_status == "no_data"
    assert apr.expense_total is None

    # Determinism check
    out2 = compute_year_analytics(records, target_year=2025)
    assert out.summary == out2.summary


def test_mixed_currencies_never_summed_together():
    ws_id, src_id = uuid.uuid4(), uuid.uuid4()
    records = [
        _rec(ws_id, src_id, "expense", date(2025, 1, 1), "USD item", numeric_value=100.0, currency="USD"),
        _rec(ws_id, src_id, "expense", date(2025, 1, 2), "EUR item", numeric_value=50.0, currency="EUR"),
    ]
    out = compute_year_analytics(records, target_year=2025)
    assert out.summary["expense_summary"]["mixed_currencies"] is True
    assert out.summary["expense_summary"]["single_currency_total"] is None
    assert out.summary["expense_summary"]["totals_by_currency"] == {"EUR": 50.0, "USD": 100.0}
    assert out.monthly[0].expense_total is None


def test_confidence_rules_and_evidence_resolution(test_env):
    client, _, _ = test_env
    ws_id = uuid.uuid4()
    s1, s2, s3 = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    recs = [
        _rec(ws_id, s1, "achievement", date(2025, 1, 1), "A1"),
        _rec(ws_id, s2, "achievement", date(2025, 2, 1), "A2"),
        _rec(ws_id, s3, "achievement", date(2025, 3, 1), "A3"),
        _rec(ws_id, s1, "goal", date(2025, 4, 1), "G1"),
        _rec(ws_id, s2, "goal", date(2025, 5, 1), "G2"),
    ]
    high = compute_deterministic_confidence(classification="FACT", evidence_records=recs, months_with_data_count=12)
    assert high.level == "high"
    assert high.score == 1.0

    # HYPOTHESIS capped at 0.65
    hyp = compute_deterministic_confidence(classification="HYPOTHESIS", evidence_records=recs, months_with_data_count=12)
    assert hyp.score <= 0.65
    assert hyp.level == "medium"

    # Zero evidence -> insufficient
    ins = compute_deterministic_confidence(classification="FACT", evidence_records=[], months_with_data_count=6)
    assert ins.level == "insufficient"
    assert ins.score <= 0.20

    # API integration: analytics endpoint works without Gemini configured
    user = register_user(client, "analyst@example.com")
    user_ws = user["default_workspace_id"]
    resp = client.post(
        "/api/v1/analytics/run",
        json={"workspace_id": user_ws, "year": 2025, "include_ai": False},
        headers=auth_headers(user),
    )
    assert resp.status_code == 200
    assert resp.json()["status"] == "completed"
    assert len(resp.json()["monthly_metrics"]) == 12
    assert resp.json()["summary_payload"]["missing_months"] == list(range(1, 13))
