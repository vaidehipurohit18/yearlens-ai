"""Deterministic, reproducible Python analytics engine independent of Gemini."""

from __future__ import annotations

import statistics
import uuid
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import date
from typing import Any

from app.database.models import ExtractedRecord

_COMPLETED_STATUSES = frozenset({"completed", "complete", "done", "achieved", "finished", "shipped", "closed"})
_POSTPONED_STATUSES = frozenset({"postponed", "deferred", "delayed", "rescheduled", "pushed", "snoozed"})
_INACTIVITY_CATEGORIES = frozenset({"confirmed_inactivity", "inactive", "sabbatical", "break"})


@dataclass
class MonthlyBucket:
    year: int
    month: int
    data_status: str  # has_data | no_data | incomplete | confirmed_inactivity
    total_records: int = 0
    journal_count: int = 0
    calendar_event_count: int = 0
    activity_count: int = 0
    achievement_count: int = 0
    project_milestone_count: int = 0
    completed_milestone_count: int = 0
    goal_count: int = 0
    completed_goal_count: int = 0
    postponed_goal_count: int = 0
    habit_count: int = 0
    reflection_count: int = 0
    expense_count: int = 0
    expense_total: float | None = None
    expense_by_currency: dict[str, float] = field(default_factory=dict)
    source_types_present: list[str] = field(default_factory=list)
    metrics_json: dict[str, Any] = field(default_factory=dict)
    record_ids: list[uuid.UUID] = field(default_factory=list)
    source_ids: list[uuid.UUID] = field(default_factory=list)


@dataclass
class DeterministicInsightCandidate:
    title: str
    description: str
    classification: str  # FACT | INSUFFICIENT_EVIDENCE
    category: str
    period_label: str
    period_start: date | None
    period_end: date | None
    record_ids: list[uuid.UUID]
    source_ids: list[uuid.UUID]
    supporting_months: list[int]
    limitations: list[str]


@dataclass
class AnalyticsOutput:
    target_year: int
    monthly: list[MonthlyBucket]
    summary: dict[str, Any]
    analytics_payload: dict[str, Any]
    fact_insights: list[DeterministicInsightCandidate]


def _normalize_status(value: str | None) -> str:
    return (value or "").strip().lower().replace(" ", "_").replace("-", "_")


def _is_completed(rec: ExtractedRecord) -> bool:
    st = _normalize_status(rec.status)
    return st in _COMPLETED_STATUSES


def _is_postponed(rec: ExtractedRecord) -> bool:
    st = _normalize_status(rec.status)
    if st in _POSTPONED_STATUSES:
        return True
    attrs = rec.attributes or {}
    for k in ("postponed_count", "defer_count", "rescheduled_count"):
        v = attrs.get(k)
        if v is not None:
            try:
                if int(float(v)) >= 1:
                    return True
            except (ValueError, TypeError):
                pass
    return False


def compute_year_analytics(
    records: list[ExtractedRecord],
    *,
    target_year: int,
    source_type_by_id: dict[uuid.UUID, str] | None = None,
) -> AnalyticsOutput:
    """Compute reproducible yearly and monthly analytics from stored ExtractedRecords."""
    source_types = source_type_by_id or {}
    year_records = [r for r in records if r.record_year == target_year]
    undated_records = [r for r in records if r.record_year is None]

    # Organize into 12 monthly buckets
    by_month: dict[int, list[ExtractedRecord]] = {m: [] for m in range(1, 13)}
    for rec in year_records:
        if rec.record_month and 1 <= rec.record_month <= 12:
            by_month[rec.record_month].append(rec)

    monthly_buckets: list[MonthlyBucket] = []
    for month in range(1, 13):
        recs = by_month[month]
        bucket = MonthlyBucket(year=target_year, month=month, data_status="no_data")
        if not recs:
            monthly_buckets.append(bucket)
            continue

        bucket.total_records = len(recs)
        bucket.record_ids = [r.id for r in recs]
        bucket.source_ids = list(dict.fromkeys(r.source_id for r in recs))

        src_types_set: set[str] = set()
        currencies: dict[str, float] = defaultdict(float)
        has_valid_expense = False
        has_partial = False
        has_only_inactivity_marker = True

        for r in recs:
            stype = source_types.get(r.source_id, r.record_type)
            src_types_set.add(stype)
            if r.extraction_status != "valid":
                has_partial = True
            cat_lc = _normalize_status(r.category)
            st_lc = _normalize_status(r.status)
            if cat_lc not in _INACTIVITY_CATEGORIES and st_lc not in _INACTIVITY_CATEGORIES:
                has_only_inactivity_marker = False

            rt = r.record_type
            if rt == "journal_entry":
                bucket.journal_count += 1
            elif rt == "calendar_event":
                bucket.calendar_event_count += 1
            elif rt == "activity":
                bucket.activity_count += 1
            elif rt == "achievement":
                bucket.achievement_count += 1
            elif rt == "project_milestone":
                bucket.project_milestone_count += 1
                if _is_completed(r):
                    bucket.completed_milestone_count += 1
            elif rt == "goal":
                bucket.goal_count += 1
                if _is_completed(r):
                    bucket.completed_goal_count += 1
                if _is_postponed(r):
                    bucket.postponed_goal_count += 1
            elif rt == "habit":
                bucket.habit_count += 1
            elif rt == "reflection":
                bucket.reflection_count += 1
            elif rt == "expense":
                bucket.expense_count += 1
                if r.numeric_value is not None:
                    has_valid_expense = True
                    curr = (r.currency or "UNSPECIFIED").upper()
                    currencies[curr] += float(r.numeric_value)

        bucket.source_types_present = sorted(src_types_set)
        bucket.expense_by_currency = {k: round(v, 2) for k, v in sorted(currencies.items())}
        # Only set single expense_total when all recorded expenses share one currency
        if has_valid_expense and len(currencies) == 1:
            only_val = next(iter(currencies.values()))
            bucket.expense_total = round(only_val, 2)
        elif has_valid_expense and len(currencies) > 1:
            bucket.expense_total = None  # Avoid mixing currencies silently!
        else:
            bucket.expense_total = None  # No valid numeric expense data ≠ 0

        if has_only_inactivity_marker:
            bucket.data_status = "confirmed_inactivity"
        elif has_partial:
            bucket.data_status = "incomplete"
        else:
            bucket.data_status = "has_data"

        bucket.metrics_json = {
            "expense_by_currency": bucket.expense_by_currency,
            "mixed_currencies": len(currencies) > 1,
            "distinct_sources": len(bucket.source_ids),
            "partial_records": sum(1 for r in recs if r.extraction_status != "valid"),
        }
        monthly_buckets.append(bucket)

    # Coverage metrics
    months_with_data = [b.month for b in monthly_buckets if b.total_records > 0]
    missing_months = [b.month for b in monthly_buckets if b.data_status == "no_data"]
    incomplete_months = [b.month for b in monthly_buckets if b.data_status == "incomplete"]
    distinct_sources = sorted({str(r.source_id) for r in year_records})

    # Record type totals
    type_counts = Counter(r.record_type for r in year_records)
    category_counts = Counter((r.category or "uncategorized").strip().lower() for r in year_records if r.category)

    # Goal stats
    goals = [r for r in year_records if r.record_type == "goal"]
    completed_goals = [g for g in goals if _is_completed(g)]
    postponed_goals = [g for g in goals if _is_postponed(g)]
    goal_completion_rate = (
        round(len(completed_goals) / len(goals), 4) if goals else None
    )

    # Repeatedly postponed goal tracking (grouped by normalized title)
    postponed_by_title: dict[str, list[ExtractedRecord]] = defaultdict(list)
    for g in postponed_goals:
        postponed_by_title[g.title.strip().lower()].append(g)
    repeatedly_postponed: list[dict[str, Any]] = []
    for title_key, recs in sorted(postponed_by_title.items()):
        max_attr_count = 0
        for rec in recs:
            attrs = rec.attributes or {}
            for k in ("postponed_count", "defer_count", "rescheduled_count"):
                try:
                    max_attr_count = max(max_attr_count, int(float(attrs.get(k, 0) or 0)))
                except (ValueError, TypeError):
                    pass
        occurrences = max(len(recs), max_attr_count)
        if occurrences >= 2 or len(recs) >= 1:
            repeatedly_postponed.append(
                {
                    "title": recs[0].title,
                    "occurrences": occurrences,
                    "is_repeatedly_postponed": occurrences >= 2,
                    "months": sorted({r.record_month for r in recs if r.record_month}),
                    "record_ids": [str(r.id) for r in recs],
                    "source_ids": list({str(r.source_id) for r in recs}),
                }
            )
    repeatedly_postponed.sort(key=lambda x: (-x["occurrences"], x["title"]))

    # Milestone stats
    milestones = [r for r in year_records if r.record_type == "project_milestone"]
    completed_milestones = [m for m in milestones if _is_completed(m)]
    milestone_completion_rate = (
        round(len(completed_milestones) / len(milestones), 4) if milestones else None
    )

    # Expense summaries (strictly per-currency)
    expenses = [r for r in year_records if r.record_type == "expense"]
    expenses_with_amount = [e for e in expenses if e.numeric_value is not None]
    expense_by_currency: dict[str, float] = defaultdict(float)
    expense_by_category: dict[str, dict[str, float]] = defaultdict(lambda: defaultdict(float))
    for e in expenses_with_amount:
        curr = (e.currency or "UNSPECIFIED").upper()
        val = float(e.numeric_value)
        expense_by_currency[curr] += val
        cat = (e.category or "uncategorized").strip().lower()
        expense_by_category[curr][cat] += val
    expense_by_currency_clean = {k: round(v, 2) for k, v in sorted(expense_by_currency.items())}
    expense_single_total = (
        next(iter(expense_by_currency_clean.values()))
        if len(expense_by_currency_clean) == 1
        else None
    )
    expense_by_category_clean = {
        curr: {cat: round(val, 2) for cat, val in sorted(cats.items(), key=lambda x: -x[1])}
        for curr, cats in sorted(expense_by_category.items())
    }

    # Month-over-month comparisons (only between consecutive months with data)
    mom_changes: list[dict[str, Any]] = []
    for i in range(1, 12):
        prev_b = monthly_buckets[i - 1]
        curr_b = monthly_buckets[i]
        if prev_b.total_records == 0 or curr_b.total_records == 0:
            continue
        delta = curr_b.total_records - prev_b.total_records
        pct = round((delta / prev_b.total_records) * 100.0, 2)
        mom_changes.append(
            {
                "from_month": prev_b.month,
                "to_month": curr_b.month,
                "from_total": prev_b.total_records,
                "to_total": curr_b.total_records,
                "delta": delta,
                "pct_change": pct,
            }
        )

    # Anomaly detection (activity volume deviating >= 1.5x stdev from active-month mean)
    anomalies: list[dict[str, Any]] = []
    active_totals = [b.total_records for b in monthly_buckets if b.total_records > 0]
    if len(active_totals) >= 4:
        mean_val = statistics.mean(active_totals)
        stdev_val = statistics.pstdev(active_totals)
        if stdev_val > 0:
            for b in monthly_buckets:
                if b.total_records == 0:
                    continue
                z = (b.total_records - mean_val) / stdev_val
                if abs(z) >= 1.5:
                    anomalies.append(
                        {
                            "month": b.month,
                            "total_records": b.total_records,
                            "mean_active_month": round(mean_val, 2),
                            "z_score": round(z, 2),
                            "direction": "spike" if z > 0 else "dip",
                            "record_ids": [str(rid) for rid in b.record_ids[:10]],
                        }
                    )

    summary = {
        "target_year": target_year,
        "total_records": len(year_records),
        "undated_record_count": len(undated_records),
        "distinct_source_count": len(distinct_sources),
        "months_with_data": months_with_data,
        "months_with_data_count": len(months_with_data),
        "missing_months": missing_months,
        "incomplete_months": incomplete_months,
        "coverage_ratio": round(len(months_with_data) / 12.0, 4),
        "record_type_counts": dict(sorted(type_counts.items())),
        "achievement_count": type_counts.get("achievement", 0),
        "goal_summary": {
            "total": len(goals),
            "completed": len(completed_goals),
            "postponed": len(postponed_goals),
            "completion_rate": goal_completion_rate,
            "repeatedly_postponed_count": sum(1 for g in repeatedly_postponed if g["is_repeatedly_postponed"]),
        },
        "milestone_summary": {
            "total": len(milestones),
            "completed": len(completed_milestones),
            "completion_rate": milestone_completion_rate,
        },
        "expense_summary": {
            "record_count": len(expenses),
            "records_with_valid_amount": len(expenses_with_amount),
            "missing_amount_count": len(expenses) - len(expenses_with_amount),
            "single_currency_total": expense_single_total,
            "totals_by_currency": expense_by_currency_clean,
            "mixed_currencies": len(expense_by_currency_clean) > 1,
        },
    }

    analytics_payload = {
        "target_year": target_year,
        "summary": summary,
        "top_categories": [
            {"category": cat, "count": cnt} for cat, cnt in category_counts.most_common(12)
        ],
        "repeatedly_postponed_goals": repeatedly_postponed,
        "expense_by_category": expense_by_category_clean,
        "month_over_month_changes": mom_changes,
        "anomalies": anomalies,
    }

    # Build deterministic FACT & INSUFFICIENT_EVIDENCE insights
    fact_insights: list[DeterministicInsightCandidate] = []

    if not year_records:
        fact_insights.append(
            DeterministicInsightCandidate(
                title=f"No dated records available for {target_year}",
                description=(
                    f"No records dated in {target_year} were found in this workspace. "
                    "Absence of records does not imply inactivity; upload data or check undated records."
                ),
                classification="INSUFFICIENT_EVIDENCE",
                category="coverage",
                period_label=str(target_year),
                period_start=date(target_year, 1, 1),
                period_end=date(target_year, 12, 31),
                record_ids=[],
                source_ids=[],
                supporting_months=[],
                limitations=[
                    "Zero dated records available for deterministic analysis.",
                    f"{len(undated_records)} undated record(s) exist outside monthly timelines."
                    if undated_records
                    else "No undated records present.",
                ],
            )
        )
    else:
        # 1. Coverage fact
        cov_desc = (
            f"Recorded {len(year_records)} item(s) across {len(months_with_data)} of 12 months "
            f"({round(len(months_with_data)/12*100)}%) from {len(distinct_sources)} source(s)."
        )
        if missing_months:
            cov_desc += (
                f" Missing months with no recorded data: {', '.join(str(m) for m in missing_months)}. "
                "Missing data is not treated as confirmed inactivity."
            )
        fact_insights.append(
            DeterministicInsightCandidate(
                title=f"{target_year} Data Coverage: {len(months_with_data)}/12 months",
                description=cov_desc,
                classification="FACT",
                category="coverage",
                period_label=str(target_year),
                period_start=date(target_year, 1, 1),
                period_end=date(target_year, 12, 31),
                record_ids=[r.id for r in year_records[:15]],
                source_ids=list(dict.fromkeys(r.source_id for r in year_records)),
                supporting_months=months_with_data,
                limitations=(
                    [f"No records available for month(s): {missing_months}."] if missing_months else []
                )
                + ([f"{len(undated_records)} undated record(s) excluded from monthly counts."] if undated_records else []),
            )
        )

        # 2. Achievements fact
        achievements = [r for r in year_records if r.record_type == "achievement"]
        if achievements:
            fact_insights.append(
                DeterministicInsightCandidate(
                    title=f"{len(achievements)} Recorded Achievement(s) in {target_year}",
                    description=(
                        f"{len(achievements)} achievement record(s) were logged across "
                        f"{len({a.record_month for a in achievements if a.record_month})} month(s)."
                    ),
                    classification="FACT",
                    category="achievement",
                    period_label=str(target_year),
                    period_start=date(target_year, 1, 1),
                    period_end=date(target_year, 12, 31),
                    record_ids=[a.id for a in achievements[:15]],
                    source_ids=list(dict.fromkeys(a.source_id for a in achievements)),
                    supporting_months=sorted({a.record_month for a in achievements if a.record_month}),
                    limitations=["Only reflects achievements explicitly recorded in uploaded sources."],
                )
            )

        # 3. Goal completion fact
        if goals:
            rate_str = f"{round((goal_completion_rate or 0) * 100, 1)}%"
            fact_insights.append(
                DeterministicInsightCandidate(
                    title=f"Goal Completion: {len(completed_goals)}/{len(goals)} ({rate_str})",
                    description=(
                        f"Out of {len(goals)} goal record(s) in {target_year}, "
                        f"{len(completed_goals)} are marked completed and {len(postponed_goals)} "
                        "carry postponed/deferred status."
                    ),
                    classification="FACT",
                    category="goals",
                    period_label=str(target_year),
                    period_start=date(target_year, 1, 1),
                    period_end=date(target_year, 12, 31),
                    record_ids=[g.id for g in goals[:15]],
                    source_ids=list(dict.fromkeys(g.source_id for g in goals)),
                    supporting_months=sorted({g.record_month for g in goals if g.record_month}),
                    limitations=["Depends on status labels present in uploaded goal records."],
                )
            )

        # 4. Repeatedly postponed goals fact
        repeated = [g for g in repeatedly_postponed if g["is_repeatedly_postponed"]]
        if repeated:
            rep_ids = [uuid.UUID(rid) for item in repeated for rid in item["record_ids"]]
            rep_src_ids = list({uuid.UUID(sid) for item in repeated for sid in item["source_ids"]})
            titles = ", ".join(item["title"] for item in repeated[:3])
            fact_insights.append(
                DeterministicInsightCandidate(
                    title=f"{len(repeated)} Repeatedly Postponed Goal(s) Detected",
                    description=(
                        f"The following goal(s) show repeated postponement across records: {titles}."
                    ),
                    classification="FACT",
                    category="goals",
                    period_label=str(target_year),
                    period_start=date(target_year, 1, 1),
                    period_end=date(target_year, 12, 31),
                    record_ids=rep_ids[:15],
                    source_ids=rep_src_ids,
                    supporting_months=sorted({m for item in repeated for m in item["months"]}),
                    limitations=["Does not assume the underlying reason for postponement without supporting journal context."],
                )
            )

        # 5. Expense summary fact
        if expenses_with_amount:
            parts = [f"{curr} {amt:,.2f}" for curr, amt in expense_by_currency_clean.items()]
            missing_amt = len(expenses) - len(expenses_with_amount)
            lims = ["Totals are calculated per currency and never combined across currencies."]
            if missing_amt:
                lims.append(f"{missing_amt} expense record(s) lacked valid numeric amounts and were excluded from totals.")
            fact_insights.append(
                DeterministicInsightCandidate(
                    title=f"Recorded Expenses Summary ({len(expenses_with_amount)} entries)",
                    description=f"Total recorded expenses with valid amounts: {', '.join(parts)}.",
                    classification="FACT",
                    category="expenses",
                    period_label=str(target_year),
                    period_start=date(target_year, 1, 1),
                    period_end=date(target_year, 12, 31),
                    record_ids=[e.id for e in expenses_with_amount[:15]],
                    source_ids=list(dict.fromkeys(e.source_id for e in expenses_with_amount)),
                    supporting_months=sorted({e.record_month for e in expenses_with_amount if e.record_month}),
                    limitations=lims,
                )
            )

        # 6. Notable anomalies
        for anom in anomalies[:3]:
            m_num = anom["month"]
            m_recs = by_month[m_num]
            fact_insights.append(
                DeterministicInsightCandidate(
                    title=f"Activity {anom['direction'].title()} in {target_year}-{m_num:02d}",
                    description=(
                        f"Month {target_year}-{m_num:02d} had {anom['total_records']} recorded item(s), "
                        f"compared to an active-month mean of {anom['mean_active_month']} "
                        f"(z-score {anom['z_score']})."
                    ),
                    classification="FACT",
                    category="trend",
                    period_label=f"{target_year}-{m_num:02d}",
                    period_start=date(target_year, m_num, 1),
                    period_end=date(target_year, m_num, 28),
                    record_ids=[r.id for r in m_recs[:10]],
                    source_ids=list(dict.fromkeys(r.source_id for r in m_recs)),
                    supporting_months=[m_num],
                    limitations=["Reflects volume of recorded data, not necessarily intensity of real-world activity."],
                )
            )

        # 7. Missing periods explicitly surfaced as INSUFFICIENT_EVIDENCE
        if missing_months:
            fact_insights.append(
                DeterministicInsightCandidate(
                    title=f"Missing Data Period(s): {', '.join(f'{target_year}-{m:02d}' for m in missing_months[:6])}",
                    description=(
                        f"No records were found for {len(missing_months)} month(s) in {target_year}. "
                        "No conclusions about activity, habits, or outcomes can be drawn for those months."
                    ),
                    classification="INSUFFICIENT_EVIDENCE",
                    category="coverage",
                    period_label=str(target_year),
                    period_start=date(target_year, 1, 1),
                    period_end=date(target_year, 12, 31),
                    record_ids=[],
                    source_ids=[],
                    supporting_months=[],
                    limitations=["Missing periods reflect absent records rather than confirmed inactivity."],
                )
            )

    return AnalyticsOutput(
        target_year=target_year,
        monthly=monthly_buckets,
        summary=summary,
        analytics_payload=analytics_payload,
        fact_insights=fact_insights,
    )
