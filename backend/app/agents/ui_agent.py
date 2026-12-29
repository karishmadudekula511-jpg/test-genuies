"""Agent 2: UI Detection Agent - analyzes visible components, screenshot heuristics, and layout anomalies."""

from __future__ import annotations

from typing import Any

from app.services.visual_analyzer import analyze_visual_heuristics


async def run_ui_detection_agent(context: dict[str, Any]) -> dict[str, Any]:
    elements = context.get("elements", [])
    browser_heuristics = context.get("visual_heuristics", [])
    screenshot_path = context.get("screenshot_path")

    visible_count = sum(1 for e in elements if e.get("is_visible", True))
    hidden_count = len(elements) - visible_count

    findings = analyze_visual_heuristics(elements, browser_heuristics, screenshot_path)
    logs = [
        f"Evaluated {len(elements)} DOM elements ({visible_count} visible, {hidden_count} hidden/collapsed).",
        f"Captured {len(findings)} visual layout heuristic observation(s) (marked non-verified until tester review).",
    ]

    return {
        "visible_components": visible_count,
        "hidden_components": hidden_count,
        "visual_findings": findings,
        "screenshot_analyzed": bool(screenshot_path),
        "summary": f"Inspected {visible_count} visible UI components and flagged {len(findings)} visual heuristic(s).",
        "logs": logs,
    }
