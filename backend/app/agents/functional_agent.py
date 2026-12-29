"""Agent 3: Functional Analysis Agent - maps interactive controls to user workflows and form indicators."""

from __future__ import annotations

from typing import Any


async def run_functional_analysis_agent(context: dict[str, Any]) -> dict[str, Any]:
    elements = context.get("elements", [])
    workflows: list[dict[str, Any]] = []

    forms = [e for e in elements if e.get("element_type") == "form"]
    emails = [e for e in elements if e.get("element_type") == "email_field"]
    passwords = [e for e in elements if e.get("element_type") == "password_field"]
    searches = [e for e in elements if e.get("element_type") == "search_field"]
    dropdowns = [e for e in elements if e.get("element_type") == "dropdown"]
    buttons = [e for e in elements if e.get("element_type") in ("button", "submit_button")]

    if emails and passwords:
        workflows.append(
            {
                "workflow_name": "Authentication / Credential Entry Flow",
                "indicators": [emails[0].get("selector"), passwords[0].get("selector")],
                "suggested_scenarios": ["Valid credential format submission", "Invalid email format rejection", "Empty password validation"],
            }
        )
    if searches:
        workflows.append(
            {
                "workflow_name": "Search & Filter Flow",
                "indicators": [s.get("selector") for s in searches[:3]],
                "suggested_scenarios": ["Standard keyword search", "Empty search handling", "Special character sanitization"],
            }
        )
    if forms:
        workflows.append(
            {
                "workflow_name": f"Form Submission Workflow ({len(forms)} form(s))",
                "indicators": [f.get("selector") for f in forms[:3]],
                "suggested_scenarios": ["Required field enforcement", "Successful valid form submission"],
            }
        )
    if dropdowns:
        workflows.append(
            {
                "workflow_name": "Dropdown & Option Selection",
                "indicators": [d.get("selector") for d in dropdowns[:3]],
                "suggested_scenarios": ["Option switching", "Default selection state check"],
            }
        )
    if buttons and not workflows:
        workflows.append(
            {
                "workflow_name": "Interactive Action Triggers",
                "indicators": [b.get("selector") for b in buttons[:4]],
                "suggested_scenarios": ["Button click responsiveness", "Navigation state verification"],
            }
        )

    logs = [
        f"Analyzed {len(forms)} form(s), {len(buttons)} button(s), {len(searches)} search bar(s), and {len(dropdowns)} dropdown(s).",
        f"Synthesized {len(workflows)} functional user interaction flow(s).",
    ]

    return {
        "workflows": workflows,
        "summary": f"Identified {len(workflows)} core user interaction workflow(s) from DOM indicators.",
        "logs": logs,
    }
