"""Agent 7: Test Coverage Agent - maps detected elements to scenarios and identifies uncovered gaps."""

from __future__ import annotations

from typing import Any

from app.services.coverage_analyzer import calculate_element_coverage


async def run_coverage_agent(context: dict[str, Any]) -> dict[str, Any]:
    elements = context.get("elements", [])
    test_cases = context.get("test_cases", [])

    report = calculate_element_coverage(elements, test_cases)
    logs = [
        f"Mapped {len(test_cases)} test cases against {report['total_eligible_elements']} eligible webpage elements.",
        f"Computed Element Coverage = {report['coverage_percentage']}% ({report['covered_elements']}/{report['total_eligible_elements']}).",
        f"Identified {report['uncovered_elements']} uncovered element(s) with suggested missing scenarios.",
    ]

    return {
        "coverage_report": report,
        "summary": f"Element coverage is {report['coverage_percentage']}% ({report['covered_elements']} covered, {report['uncovered_elements']} uncovered).",
        "logs": logs,
    }
