"""Element-based smart test coverage calculator (explicitly distinct from code coverage)."""

from __future__ import annotations

from collections import defaultdict
from typing import Any


def calculate_element_coverage(
    elements: list[dict[str, Any]],
    test_cases: list[dict[str, Any]],
) -> dict[str, Any]:
    """
    Calculate Detected Element Coverage =
    (Number of detected elements mapped to at least one test case / Total eligible detected elements) * 100
    """
    eligible = [e for e in elements if e.get("is_eligible_for_coverage", True)]
    eligible_ids = {e["id"] for e in eligible}

    covered_ids: set[int] = set()
    for tc in test_cases:
        rel_id = tc.get("related_element_id")
        if rel_id and rel_id in eligible_ids:
            covered_ids.add(rel_id)

    total_eligible = len(eligible)
    covered_count = len(covered_ids)
    uncovered_elements = [e for e in eligible if e["id"] not in covered_ids]
    uncovered_count = len(uncovered_elements)
    coverage_pct = round((covered_count / total_eligible) * 100, 2) if total_eligible > 0 else 0.0

    # Breakdown by element type for coverage heatmap
    by_type_stats: dict[str, dict[str, Any]] = defaultdict(lambda: {"total": 0, "covered": 0, "percentage": 0.0})
    for e in eligible:
        etype = e.get("element_type", "other")
        by_type_stats[etype]["total"] += 1
        if e["id"] in covered_ids:
            by_type_stats[etype]["covered"] += 1

    for etype, stats in by_type_stats.items():
        t = stats["total"]
        c = stats["covered"]
        stats["percentage"] = round((c / t) * 100, 1) if t > 0 else 0.0

    missing_scenarios = []
    for ue in uncovered_elements[:15]:
        missing_scenarios.append(
            {
                "element_id": ue["id"],
                "element_type": ue.get("element_type"),
                "element_name": ue.get("element_name") or ue.get("selector"),
                "selector": ue.get("selector"),
                "suggested_scenario": f"Verify interaction and validation behavior for {ue.get('element_type')} '{ue.get('element_name') or ue.get('selector')}'.",
            }
        )

    return {
        "total_eligible_elements": total_eligible,
        "covered_elements": covered_count,
        "uncovered_elements": uncovered_count,
        "coverage_percentage": coverage_pct,
        "breakdown_by_type": dict(by_type_stats),
        "uncovered_element_ids": [ue["id"] for ue in uncovered_elements],
        "missing_scenarios": missing_scenarios,
    }
