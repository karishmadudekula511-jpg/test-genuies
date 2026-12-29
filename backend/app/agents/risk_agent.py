"""Agent 6: Risk Prioritization Agent - evaluates impact, likelihood, evidence, and assigns priority reasons."""

from __future__ import annotations

from typing import Any


async def run_risk_prioritization_agent(context: dict[str, Any]) -> dict[str, Any]:
    test_cases = context.get("test_cases", [])
    elements_by_id = {e.get("id"): e for e in context.get("elements", [])}

    high = med = low = 0
    for tc in test_cases:
        cat = tc.get("category", "Functional")
        rel_el = elements_by_id.get(tc.get("related_element_id")) or {}
        etype = rel_el.get("element_type", "")
        required = bool(rel_el.get("required"))
        scenario_lower = str(tc.get("scenario", "")).lower()

        # Evidence-based risk scoring
        if etype in ("password_field", "email_field", "submit_button", "form") or cat == "Security" or "auth" in scenario_lower:
            tc["priority"] = "High"
            tc["risk_reason"] = (
                "High impact & likelihood: targets authentication, credential, form submission, or security boundary controls."
            )
            high += 1
        elif required or cat in ("Negative", "Positive") and etype in ("search_field", "input_field", "dropdown"):
            tc["priority"] = "Medium"
            tc["risk_reason"] = (
                "Medium risk: validates core user input, required field constraints, or primary interactive workflows."
            )
            med += 1
        elif cat == "Edge":
            tc["priority"] = "Medium" if etype in ("search_field", "password_field", "textarea") else "Low"
            tc["risk_reason"] = (
                "Boundary/edge resilience check; lower probability under normal traffic but guards against UI/validation crashes."
            )
            if tc["priority"] == "Medium":
                med += 1
            else:
                low += 1
        else:
            tc["priority"] = tc.get("priority") if tc.get("priority") in ("High", "Medium", "Low") else "Low"
            tc["risk_reason"] = (
                "Standard functional or navigation verification with localized impact if degraded."
            )
            if tc["priority"] == "High":
                high += 1
            elif tc["priority"] == "Medium":
                med += 1
            else:
                low += 1

    logs = [
        f"Evaluated risk impact and likelihood across {len(test_cases)} test cases.",
        f"Assigned priorities -> High: {high}, Medium: {med}, Low: {low}.",
    ]

    return {
        "distribution": {"High": high, "Medium": med, "Low": low},
        "test_cases": test_cases,
        "summary": f"Risk-prioritized {len(test_cases)} scenarios (High: {high}, Medium: {med}, Low: {low}).",
        "logs": logs,
    }
