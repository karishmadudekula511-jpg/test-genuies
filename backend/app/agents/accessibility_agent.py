"""Agent 8: Accessibility Agent - detects observable accessibility indicators and suggests fixes."""

from __future__ import annotations

from typing import Any

from app.services.accessibility_checker import run_accessibility_checks


async def run_accessibility_agent(context: dict[str, Any]) -> dict[str, Any]:
    elements = context.get("elements", [])
    contrast_samples = context.get("low_contrast_samples", [])
    issues = run_accessibility_checks(elements, contrast_samples)

    by_sev: dict[str, int] = {}
    for issue in issues:
        s = issue.get("severity", "Medium")
        by_sev[s] = by_sev.get(s, 0) + 1

    logs = [
        f"Audited {len(elements)} elements for alt text, form labels, button names, heading hierarchy, and contrast.",
        f"Detected {len(issues)} accessibility indicator(s) (non-certification): {by_sev}.",
    ]

    return {
        "accessibility_issues": issues,
        "severity_counts": by_sev,
        "summary": f"Identified {len(issues)} accessibility indicator(s) requiring attention.",
        "logs": logs,
    }
