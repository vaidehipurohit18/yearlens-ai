"""ReportLab PDF builder for YearLens AI year-in-review reports."""

from __future__ import annotations

import io
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from app.database.models import ActionPlan, Insight, MonthlyMetric


def _safe(text: str | None) -> str:
    return escape((text or "").replace("\r", " ").strip())


def build_year_report_pdf(
    *,
    title: str,
    target_year: int,
    workspace_name: str,
    is_synthetic: bool,
    exclude_private: bool,
    summary: dict,
    monthly_metrics: list[MonthlyMetric],
    insights: list[Insight],
    action_plan: ActionPlan | None = None,
) -> bytes:
    """Render a clean, structured PDF report in memory (no local filesystem persistence)."""
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=2 * cm,
        rightMargin=2 * cm,
        topMargin=2 * cm,
        bottomMargin=2 * cm,
        title=title,
        author="YearLens AI",
    )

    styles = getSampleStyleSheet()
    heading_style = ParagraphStyle(
        "YLHeading",
        parent=styles["Heading2"],
        textColor=colors.HexColor("#1E293B"),
        spaceBefore=14,
        spaceAfter=6,
    )
    body_style = ParagraphStyle(
        "YLBody",
        parent=styles["BodyText"],
        fontSize=9.5,
        leading=13,
        textColor=colors.HexColor("#334155"),
    )
    meta_style = ParagraphStyle(
        "YLMeta",
        parent=styles["BodyText"],
        fontSize=8.5,
        leading=11,
        textColor=colors.HexColor("#64748B"),
    )

    story: list = []

    # Header
    story.append(Paragraph(_safe(title), styles["Title"]))
    subtitle_parts = [f"Workspace: {_safe(workspace_name)}", f"Year: {target_year}"]
    if exclude_private:
        subtitle_parts.append("Private sections excluded")
    if is_synthetic:
        subtitle_parts.append("SYNTHETIC DEMONSTRATION DATA")
    story.append(Paragraph(" | ".join(subtitle_parts), meta_style))
    story.append(Spacer(1, 12))

    # 1. Year Overview
    story.append(Paragraph("1. Year Overview", heading_style))
    total_records = summary.get("total_records", 0)
    months_with_data = summary.get("months_with_data_count", 0)
    missing_months = summary.get("missing_months", [])
    goal_sum = summary.get("goal_summary", {})
    exp_sum = summary.get("expense_summary", {})
    overview_lines = [
        f"Total dated records: <b>{total_records}</b> across <b>{months_with_data}/12</b> months "
        f"({summary.get('distinct_source_count', 0)} distinct source(s)).",
        f"Recorded achievements: <b>{summary.get('achievement_count', 0)}</b>.",
        f"Goals: <b>{goal_sum.get('completed', 0)}/{goal_sum.get('total', 0)}</b> completed; "
        f"<b>{goal_sum.get('postponed', 0)}</b> postponed/deferred.",
    ]
    totals_by_curr = exp_sum.get("totals_by_currency", {})
    if totals_by_curr:
        curr_text = ", ".join(f"{escape(k)} {v:,.2f}" for k, v in totals_by_curr.items())
        overview_lines.append(f"Recorded expenses (per currency): <b>{curr_text}</b>.")
    else:
        overview_lines.append("Recorded expenses: No valid numeric expense data recorded.")
    if missing_months:
        overview_lines.append(
            f"Missing data months (not treated as inactivity): {', '.join(str(m) for m in missing_months)}."
        )
    for line in overview_lines:
        story.append(Paragraph(line, body_style))
        story.append(Spacer(1, 4))

    # 2. Monthly Metrics Table
    story.append(Paragraph("2. Monthly Metrics", heading_style))
    table_data = [["Month", "Status", "Records", "Journals", "Events", "Achiev.", "Goals (Done)", "Expenses"]]
    sorted_metrics = sorted(monthly_metrics, key=lambda m: m.month)
    if sorted_metrics:
        for mm in sorted_metrics:
            exp_str = f"{mm.expense_total:,.2f}" if mm.expense_total is not None else "—"
            table_data.append(
                [
                    f"{mm.year}-{mm.month:02d}",
                    mm.data_status,
                    str(mm.total_records),
                    str(mm.journal_count),
                    str(mm.calendar_event_count),
                    str(mm.achievement_count),
                    f"{mm.goal_count} ({mm.completed_goal_count})",
                    exp_str,
                ]
            )
    else:
        table_data.append(["—", "no_data", "0", "0", "0", "0", "0 (0)", "—"])

    tbl = Table(table_data, repeatRows=1, colWidths=[2.1 * cm, 2.5 * cm, 1.6 * cm, 1.7 * cm, 1.5 * cm, 1.6 * cm, 2.4 * cm, 2.4 * cm])
    tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F172A")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTSIZE", (0, 0), (-1, 0), 8),
                ("FONTSIZE", (0, 1), (-1, -1), 7.8),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                ("ALIGN", (2, 1), (-1, -1), "RIGHT"),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.append(tbl)
    story.append(Spacer(1, 10))

    # 3. Evidence-Backed Insights
    story.append(Paragraph("3. Evidence-Backed Insights & Patterns", heading_style))
    visible_insights = [i for i in insights if not (exclude_private and i.is_private)]
    if not visible_insights:
        story.append(Paragraph("No insights available for the selected filters.", body_style))
    else:
        for ins in visible_insights[:25]:
            header_line = (
                f"<b>[{escape(ins.classification)}]</b> {_safe(ins.title)} "
                f"<i>(Confidence: {escape(ins.confidence_level)} / {ins.confidence_score:.2f})</i>"
            )
            story.append(Paragraph(header_line, body_style))
            story.append(Paragraph(_safe(ins.description), body_style))
            if ins.limitations:
                lim_text = "Limitations: " + "; ".join(_safe(l) for l in ins.limitations[:3])
                story.append(Paragraph(lim_text, meta_style))
            story.append(Spacer(1, 6))

    # 4. Limitations & Data Quality Notice
    story.append(Paragraph("4. Methodology & Limitations", heading_style))
    story.append(
        Paragraph(
            "All numerical summaries and counts in this report are computed deterministically by Python "
            "prior to AI interpretation. Missing months indicate absent records, not confirmed inactivity. "
            "Confidence levels are calculated from deterministic rules based on sample size, coverage, "
            "source diversity, and record completeness.",
            body_style,
        )
    )

    # 5. Next-Year Priorities
    if action_plan is not None:
        story.append(Paragraph(f"5. Next-Year Priorities ({action_plan.target_year})", heading_style))
        story.append(Paragraph(f"<b>{_safe(action_plan.title)}</b>", body_style))
        if action_plan.summary:
            story.append(Paragraph(_safe(action_plan.summary), body_style))
        for idx, item in enumerate(action_plan.priorities[:8], start=1):
            p_title = item.get("title", "") if isinstance(item, dict) else str(item)
            p_rat = item.get("rationale", "") if isinstance(item, dict) else ""
            story.append(Paragraph(f"{idx}. <b>{_safe(p_title)}</b>: {_safe(p_rat)}", body_style))
        if action_plan.suggested_habits:
            story.append(Spacer(1, 4))
            story.append(
                Paragraph(
                    "<b>Suggested Habits:</b> " + "; ".join(_safe(h) for h in action_plan.suggested_habits[:6]),
                    body_style,
                )
            )

    doc.build(story)
    return buf.getvalue()
