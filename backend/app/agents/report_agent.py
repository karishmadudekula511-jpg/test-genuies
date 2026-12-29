"""Agent 10: Report Generation Agent - combines all multi-agent outputs into a structured QA summary."""

from __future__ import annotations

from typing import Any


async def run_report_generation_agent(context: dict[str, Any]) -> dict[str, Any]:
    url = context.get("url", "")
    elements = context.get("elements", [])
    test_cases = context.get("test_cases", [])
    coverage = context.get("coverage_report", {})
    a11y = context.get("accessibility_issues", [])
    visual = context.get("visual_findings", [])
    sec_obs = context.get("security_observations", [])
    scripts = context.get("scripts", [])

    recommendations: list[str] = []
    cov_pct = coverage.get("coverage_percentage", 0)
    if cov_pct < 70:
        recommendations.append(
            f"Increase element test coverage from {cov_pct}% by generating scenarios for uncovered interactive controls."
        )
    if any(i.get("severity") in ("Critical", "High") for i in a11y):
        recommendations.append("Resolve High/Critical accessibility indicators (missing button names, form labels, or image alt text).")
    if sec_obs:
        recommendations.append(f"Review {len(sec_obs)} passive HTTP security header observation(s) with infrastructure owners.")
    if visual:
        recommendations.append(f"Manually verify {len(visual)} visual layout heuristic(s) across desktop and mobile viewports.")
    if not recommendations:
        recommendations.append("Maintain regression suite and monitor future DOM changes via snapshot comparisons.")

    report_summary = {
        "url": url,
        "total_elements": len(elements),
        "total_test_cases": len(test_cases),
        "coverage_percentage": cov_pct,
        "accessibility_issues_count": len(a11y),
        "visual_heuristics_count": len(visual),
        "security_observations_count": len(sec_obs),
        "automation_scripts_count": len(scripts),
        "recommendations": recommendations,
    }

    logs = [
        "Aggregated outputs from Agents 1-9 into unified QA report summary.",
        f"Compiled {len(recommendations)} actionable testing recommendation(s).",
    ]

    return {
        "report_summary": report_summary,
        "summary": "Compiled multi-agent executive QA summary ready for Excel and PDF export.",
        "logs": logs,
    }
