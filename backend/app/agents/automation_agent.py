"""Agent 9: Automation Agent - converts selected test cases into safe Playwright Python scripts."""

from __future__ import annotations

import re
from typing import Any


def build_playwright_script(url: str, test_case: dict[str, Any], element: dict[str, Any] | None = None) -> dict[str, Any]:
    """Generate an isolated, non-destructive Playwright Python pytest-compatible test script."""
    code = test_case.get("case_code", "TC_001").replace("-", "_")
    safe_fn = re.sub(r"[^a-zA-Z0-9_]", "_", f"test_{code}_{test_case.get('scenario', '')[:32]}").lower()
    selector = (element or {}).get("selector") or ""
    etype = (element or {}).get("element_type") or ""
    test_data = str(test_case.get("test_data") or "sample_input").replace('"', '\\"')
    category = test_case.get("category", "Functional")

    selectors_used = [selector] if selector else []

    action_lines = []
    if selector:
        safe_sel = selector.replace('"', '\\"')
        action_lines.append(f'        locator = page.locator("{safe_sel}").first')
        action_lines.append("        expect(locator).to_be_visible(timeout=10000)")
        if etype in ("input_field", "email_field", "password_field", "search_field", "textarea"):
            if category == "Negative" and "(empty" in test_data.lower():
                action_lines.append('        locator.fill("")')
            else:
                action_lines.append(f'        locator.fill("{test_data[:120]}")')
            action_lines.append("        assert locator.input_value() is not None")
        elif etype in ("checkbox", "radio_button"):
            action_lines.append("        locator.click()")
        elif etype == "dropdown":
            action_lines.append("        options_count = locator.locator('option').count()")
            action_lines.append("        if options_count > 1: locator.select_option(index=1)")
        elif etype in ("button", "submit_button"):
            action_lines.append("        expect(locator).to_be_enabled()")
        elif etype == "nav_link":
            action_lines.append('        href = locator.get_attribute("href")')
            action_lines.append("        assert href is not None")
    else:
        action_lines.append("        # Page-level verification")
        action_lines.append("        assert page.title() is not None")

    script_body = "\n".join(action_lines)
    safe_url = url.replace('"', '\\"')
    scenario_doc = str(test_case.get("scenario", "")).replace('"', '\\"')

    script_content = f'''"""
Auto-generated Playwright Test Script by TestGenius AI (Agent 9: Automation Agent)
Test Case: {test_case.get("case_code")} - {scenario_doc}
Category: {category} | Priority: {test_case.get("priority")}
Target URL: {url}
Note: Review before approving automated execution.
"""

from playwright.sync_api import sync_playwright, expect


def {safe_fn}():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={{"width": 1440, "height": 900}})
        page = context.new_page()
        page.set_default_timeout(15000)

        page.goto("{safe_url}", wait_until="domcontentloaded")
        expect(page).to_have_url(lambda u: u.startswith("http"))

{script_body}

        context.close()
        browser.close()


if __name__ == "__main__":
    {safe_fn}()
    print("PASS: {test_case.get("case_code")} completed.")
'''

    return {
        "test_case_id": test_case.get("id"),
        "script_name": f"{safe_fn}.py",
        "framework": "playwright-python",
        "target_url": url,
        "selectors_used": selectors_used,
        "script_content": script_content,
        "is_approved": False,
    }


async def run_automation_agent(context: dict[str, Any]) -> dict[str, Any]:
    url = context.get("final_url") or context.get("url", "")
    test_cases = context.get("test_cases", [])
    elements_by_id = {e.get("id"): e for e in context.get("elements", [])}

    # Generate starter automation scripts for top 5 High/Medium priority test cases
    prioritized = sorted(
        test_cases,
        key=lambda t: {"High": 0, "Medium": 1, "Low": 2}.get(t.get("priority", "Low"), 3),
    )
    scripts = [
        build_playwright_script(url, tc, elements_by_id.get(tc.get("related_element_id")))
        for tc in prioritized[:5]
    ]

    logs = [
        f"Generated {len(scripts)} Playwright Python automation scripts (pending user review/approval before execution).",
    ]

    return {
        "scripts": scripts,
        "summary": f"Created {len(scripts)} downloadable Playwright automation script(s).",
        "logs": logs,
    }
