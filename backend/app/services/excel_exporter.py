"""Excel report generator using Pandas and OpenPyXL."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.config import EXPORTS_DIR


def generate_excel_report(
    analysis: dict[str, Any],
    elements: list[dict[str, Any]],
    test_cases: list[dict[str, Any]],
    coverage: dict[str, Any] | None,
    accessibility_issues: list[dict[str, Any]],
    visual_issues: list[dict[str, Any]],
    bug_predictions: list[dict[str, Any]],
) -> Path:
    """Create a multi-sheet formatted Excel workbook for the analysis."""
    import pandas as pd
    from openpyxl.styles import Font, PatternFill

    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    filename = f"TestGenius_Report_Analysis_{analysis['id']}_{timestamp}.xlsx"
    out_path = EXPORTS_DIR / filename

    summary_rows = [
        {"Metric": "Website URL", "Value": analysis.get("url")},
        {"Metric": "Domain", "Value": analysis.get("domain")},
        {"Metric": "Page Title", "Value": analysis.get("page_title")},
        {"Metric": "Analysis Date (UTC)", "Value": str(analysis.get("created_at"))},
        {"Metric": "AI Mode", "Value": analysis.get("ai_mode", "mock")},
        {"Metric": "HTTP Status", "Value": analysis.get("http_status")},
        {"Metric": "Load Time (ms)", "Value": analysis.get("load_time_ms")},
        {"Metric": "Detected Elements", "Value": len(elements)},
        {"Metric": "Generated Test Cases", "Value": len(test_cases)},
        {"Metric": "Element Coverage (%)", "Value": coverage.get("coverage_percentage", 0) if coverage else 0},
        {"Metric": "Accessibility Issues", "Value": len(accessibility_issues)},
        {"Metric": "Visual Heuristics", "Value": len(visual_issues)},
        {"Metric": "Potential Bug Predictions", "Value": len(bug_predictions)},
    ]

    tc_rows = [
        {
            "Test Case ID": tc.get("case_code"),
            "Category": tc.get("category"),
            "Priority": tc.get("priority"),
            "Scenario": tc.get("scenario"),
            "Description": tc.get("description"),
            "Preconditions": tc.get("preconditions"),
            "Test Steps": "\n".join(tc.get("test_steps") or []),
            "Test Data": tc.get("test_data"),
            "Expected Result": tc.get("expected_result"),
            "Related Element": tc.get("related_element_label"),
            "Confidence": tc.get("confidence_level"),
            "Inferred Result": "Yes" if tc.get("is_inferred") else "No",
            "Execution Status": tc.get("status"),
            "Risk Reason": tc.get("risk_reason") or "",
            "Tester Notes": tc.get("tester_notes") or "",
        }
        for tc in test_cases
    ]

    el_rows = [
        {
            "ID": el.get("id"),
            "Type": el.get("element_type"),
            "Name": el.get("element_name"),
            "Tag": el.get("html_tag"),
            "Element ID": el.get("element_id") or "",
            "Placeholder": el.get("placeholder") or "",
            "Required": "Yes" if el.get("required") else "No",
            "Accessible Name": el.get("accessible_name") or "",
            "Selector": el.get("selector"),
        }
        for el in elements
    ]

    a11y_rows = [
        {
            "Title": a.get("issue_title"),
            "Severity": a.get("severity"),
            "Rule": a.get("rule_code"),
            "Affected Element": a.get("affected_element"),
            "Explanation": a.get("explanation"),
            "Suggested Fix": a.get("suggested_fix"),
        }
        for a in accessibility_issues
    ]

    vis_rows = [
        {
            "Type": v.get("heuristic_type"),
            "Severity": v.get("severity"),
            "Location": v.get("location"),
            "Description": v.get("issue_description"),
            "Verified Defect": "Yes" if v.get("is_verified_defect") else "Heuristic Only",
            "Suggested Improvement": v.get("suggested_improvement"),
        }
        for v in visual_issues
    ]

    with pd.ExcelWriter(out_path, engine="openpyxl") as writer:
        pd.DataFrame(summary_rows).to_excel(writer, sheet_name="Summary", index=False)
        pd.DataFrame(tc_rows or [{"Info": "No test cases generated"}]).to_excel(writer, sheet_name="Test Cases", index=False)
        pd.DataFrame(el_rows or [{"Info": "No elements detected"}]).to_excel(writer, sheet_name="Detected Elements", index=False)
        pd.DataFrame(a11y_rows or [{"Info": "No accessibility issues flagged"}]).to_excel(writer, sheet_name="Accessibility", index=False)
        pd.DataFrame(vis_rows or [{"Info": "No visual heuristics flagged"}]).to_excel(writer, sheet_name="Visual Findings", index=False)

        header_fill = PatternFill(start_color="1E293B", end_color="1E293B", fill_type="solid")
        header_font = Font(color="FFFFFF", bold=True)
        for sheet_name in writer.sheets:
            ws = writer.sheets[sheet_name]
            for cell in ws[1]:
                cell.fill = header_fill
                cell.font = header_font
            for col in ws.columns:
                max_len = max((len(str(cell.value or "")) for cell in col[:60]), default=12)
                ws.column_dimensions[col[0].column_letter].width = min(max(max_len + 3, 14), 52)

    return out_path
