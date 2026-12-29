"""PDF report generator using ReportLab."""

from __future__ import annotations

from datetime import datetime, timezone
import html
from pathlib import Path
from typing import Any

from app.config import EXPORTS_DIR


def _esc(val: Any) -> str:
    return html.escape(str(val or ""), quote=True)


def generate_pdf_report(
    analysis: dict[str, Any],
    elements: list[dict[str, Any]],
    test_cases: list[dict[str, Any]],
    coverage: dict[str, Any] | None,
    accessibility_issues: list[dict[str, Any]],
    visual_issues: list[dict[str, Any]],
    bug_predictions: list[dict[str, Any]],
) -> Path:
    """Create a structured executive QA PDF report."""
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    filename = f"TestGenius_PDF_Report_{analysis['id']}_{timestamp}.pdf"
    out_path = EXPORTS_DIR / filename

    doc = SimpleDocTemplate(str(out_path), pagesize=letter, rightMargin=36, leftMargin=36, topMargin=36, bottomMargin=36)
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("TGTitle", parent=styles["Heading1"], fontSize=18, textColor=colors.HexColor("#1e3a8a"), spaceAfter=8)
    h2_style = ParagraphStyle("TGH2", parent=styles["Heading2"], fontSize=13, textColor=colors.HexColor("#312e81"), spaceBefore=12, spaceAfter=6)
    body_style = ParagraphStyle("TGBody", parent=styles["Normal"], fontSize=9.5, leading=13)

    story = [
        Paragraph("TestGenius AI - Software Testing & QA Analysis Report", title_style),
        Paragraph(f"<b>Target URL:</b> {_esc(analysis.get('url'))}", body_style),
        Paragraph(f"<b>Page Title:</b> {_esc(analysis.get('page_title') or 'N/A')} | <b>AI Mode:</b> {_esc(analysis.get('ai_mode', 'mock')).upper()}", body_style),
        Paragraph(f"<b>Analysis Date (UTC):</b> {_esc(analysis.get('created_at'))} | <b>HTTP Status:</b> {_esc(analysis.get('http_status') or 'N/A')}", body_style),
        Spacer(1, 10),
    ]

    cov_pct = coverage.get("coverage_percentage", 0) if coverage else 0
    high_cnt = sum(1 for t in test_cases if t.get("priority") == "High")
    med_cnt = sum(1 for t in test_cases if t.get("priority") == "Medium")
    low_cnt = sum(1 for t in test_cases if t.get("priority") == "Low")

    metrics_data = [
        ["Metric", "Value", "Metric", "Value"],
        ["Detected Elements", str(len(elements)), "Element Coverage", f"{cov_pct}%"],
        ["Total Test Cases", str(len(test_cases)), "High / Med / Low", f"{high_cnt} / {med_cnt} / {low_cnt}"],
        ["Accessibility Indicators", str(len(accessibility_issues)), "Visual Heuristics", str(len(visual_issues))],
        ["Bug Predictions", str(len(bug_predictions)), "Load Time", f"{analysis.get('load_time_ms') or 0} ms"],
    ]
    tbl = Table(metrics_data, colWidths=[130, 120, 130, 140])
    tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e293b")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                ("BACKGROUND", (0, 1), (-1, -1), colors.HexColor("#f8fafc")),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(tbl)

    # Test cases summary table
    story.append(Paragraph("Generated Test Cases (Top 20)", h2_style))
    tc_table_data = [["ID", "Category", "Priority", "Scenario", "Status"]]
    for tc in test_cases[:20]:
        tc_table_data.append(
            [
                tc.get("case_code", ""),
                tc.get("category", ""),
                tc.get("priority", ""),
                Paragraph(_esc(str(tc.get("scenario", ""))[:110]), body_style),
                tc.get("status", "Not Executed"),
            ]
        )
    tc_tbl = Table(tc_table_data, colWidths=[52, 68, 52, 270, 78])
    tc_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#312e81")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e1")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("PADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(tc_tbl)

    # Accessibility & Potential Issues
    story.append(Paragraph("Detected Accessibility Indicators (Not a WCAG Certification)", h2_style))
    if accessibility_issues:
        for issue in accessibility_issues[:10]:
            story.append(
                Paragraph(
                    f"• <b>[{_esc(issue.get('severity'))}] {_esc(issue.get('issue_title'))}</b> on <i>{_esc(issue.get('affected_element'))}</i>: {_esc(issue.get('suggested_fix'))}",
                    body_style,
                )
            )
    else:
        story.append(Paragraph("No automated accessibility issues were flagged on the inspected elements.", body_style))

    story.append(Paragraph("AI Potential Bug Predictions & Recommendations", h2_style))
    if bug_predictions:
        for bp in bug_predictions[:8]:
            story.append(
                Paragraph(
                    f"• <b>[{_esc(bp.get('risk_level'))}] {_esc(bp.get('potential_issue'))}</b>: {_esc(bp.get('explanation'))} <i>Suggested test:</i> {_esc(bp.get('suggested_test'))}",
                    body_style,
                )
            )
    else:
        story.append(Paragraph("No high-risk predictive anomalies detected.", body_style))

    doc.build(story)
    return out_path
