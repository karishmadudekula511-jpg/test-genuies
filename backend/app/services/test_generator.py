"""Intelligent test case, synthetic test data, duplicate detection, bug prediction, and API scenario services."""

from __future__ import annotations

from difflib import SequenceMatcher
from typing import Any

from app.services.llm_client import llm_client


def _dedupe_scenarios(cases: list[dict[str, Any]]) -> list[dict[str, Any]]:
    seen: list[str] = []
    unique: list[dict[str, Any]] = []
    for c in cases:
        sig = f"{c.get('category', '').lower()}::{c.get('scenario', '').strip().lower()}"
        if any(SequenceMatcher(None, sig, prev).ratio() > 0.88 for prev in seen):
            continue
        seen.append(sig)
        unique.append(c)
    return unique


async def generate_test_cases_for_analysis(
    page_info: dict[str, Any],
    elements: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], str]:
    """
    Generate structured Positive, Negative, Functional, and Edge test cases
    grounded strictly in detected elements. Uses LLM when configured; falls back
    to deterministic element-driven generation in explicit 'mock' mode.
    """
    interactive = [e for e in elements if e.get("is_eligible_for_coverage", True)]
    if not interactive:
        interactive = elements[:12]

    sample_summary = [
        {
            "id": e.get("id"),
            "type": e.get("element_type"),
            "name": e.get("element_name"),
            "selector": e.get("selector"),
            "placeholder": e.get("placeholder"),
            "required": e.get("required"),
            "accessible_name": e.get("accessible_name"),
        }
        for e in interactive[:28]
    ]

    mode_used = "mock"
    generated: list[dict[str, Any]] = []

    if llm_client.is_live_configured():
        sys_prompt = (
            "You are a Senior QA Architect. Generate non-duplicate software test cases grounded ONLY in the "
            "provided webpage elements. Never invent backend business rules. Mark inferred expected results clearly. "
            "Return JSON array of objects with keys: scenario, description, preconditions, test_steps (array), "
            "test_data, expected_result, priority (High|Medium|Low), category (Positive|Negative|Functional|Edge), "
            "related_element_id (int or null), related_element_label, generation_reason, confidence_level (High|Medium|Low), "
            "assumptions, is_inferred (bool)."
        )
        user_prompt = (
            f"URL: {page_info.get('url')}\n"
            f"Title: {page_info.get('page_title')}\n"
            f"Purpose: {page_info.get('page_purpose')}\n"
            f"Detected Elements:\n{sample_summary}\n\n"
            "Generate 12-20 diverse Positive, Negative, Functional, and Edge test cases covering as many distinct elements as possible."
        )
        llm_data, mode_used = await llm_client.complete_json(sys_prompt, user_prompt)
        if isinstance(llm_data, list) and llm_data:
            valid_ids = {e.get("id") for e in elements if e.get("id")}
            for item in llm_data:
                if not isinstance(item, dict) or not item.get("scenario"):
                    continue
                rel_id = item.get("related_element_id")
                if rel_id not in valid_ids:
                    rel_id = None
                generated.append(
                    {
                        "scenario": str(item.get("scenario"))[:480],
                        "description": str(item.get("description") or item.get("scenario")),
                        "preconditions": str(item.get("preconditions") or f"User opens {page_info.get('url')}."),
                        "test_steps": item.get("test_steps") if isinstance(item.get("test_steps"), list) else ["Open target webpage", "Interact with target control", "Observe UI response"],
                        "test_data": str(item.get("test_data") or ""),
                        "expected_result": str(item.get("expected_result") or "Inferred: Interface responds cleanly without client errors."),
                        "priority": item.get("priority") if item.get("priority") in ("High", "Medium", "Low") else "Medium",
                        "category": item.get("category") if item.get("category") in ("Positive", "Negative", "Functional", "Edge") else "Functional",
                        "related_element_id": rel_id,
                        "related_element_label": str(item.get("related_element_label") or ""),
                        "generation_reason": str(item.get("generation_reason") or "Generated from live LLM DOM analysis."),
                        "confidence_level": item.get("confidence_level") if item.get("confidence_level") in ("High", "Medium", "Low") else "Medium",
                        "assumptions": str(item.get("assumptions") or "Inferred from visible client-side DOM attributes; server rules not directly inspected."),
                        "is_inferred": bool(item.get("is_inferred", True)),
                    }
                )

    if not generated:
        mode_used = "mock"
        generated = _deterministic_generate_cases(page_info, interactive)

    generated = _dedupe_scenarios(generated)
    for idx, tc in enumerate(generated, start=1):
        tc["case_code"] = f"TC-{idx:03d}"
        tc["status"] = "Not Executed"
    return generated, mode_used


def generate_targeted_test_case_for_element(
    page_info: dict[str, Any],
    element: dict[str, Any],
    existing_count: int = 0,
) -> list[dict[str, Any]]:
    """Generate targeted Positive/Negative/Edge scenarios for a specific uncovered element."""
    cases = _build_cases_for_element(page_info, element, include_extra=True)
    for offset, tc in enumerate(cases, start=1):
        tc["case_code"] = f"TC-{existing_count + offset:03d}"
        tc["status"] = "Not Executed"
    return cases


def _build_cases_for_element(
    page_info: dict[str, Any],
    el: dict[str, Any],
    include_extra: bool = False,
) -> list[dict[str, Any]]:
    url = page_info.get("url", "")
    etype = el.get("element_type", "input_field")
    label = el.get("accessible_name") or el.get("element_name") or el.get("selector") or etype
    selector = el.get("selector") or el.get("html_tag", "element")
    required = bool(el.get("required"))
    cases: list[dict[str, Any]] = []

    if etype == "email_field":
        cases.append(
            {
                "scenario": f"Accept valid email format in '{label}'",
                "description": f"Verify that the email field '{label}' accepts a syntactically valid synthetic email address.",
                "preconditions": f"Webpage {url} is loaded and '{selector}' is visible.",
                "test_steps": [
                    f"Navigate to {url}",
                    f"Locate email field '{selector}'",
                    "Enter synthetic email 'qa.tester@example.com'",
                    "Move focus away or trigger client validation",
                ],
                "test_data": "qa.tester@example.com",
                "expected_result": "Inferred: Field accepts input without triggering HTML5/client email format validation error.",
                "priority": "High",
                "category": "Positive",
                "related_element_id": el.get("id"),
                "related_element_label": label,
                "generation_reason": f"Detected email input control ({selector}).",
                "confidence_level": "High",
                "assumptions": "Assumes standard RFC-like email format validation on client side.",
                "is_inferred": True,
            }
        )
        cases.append(
            {
                "scenario": f"Reject malformed email format in '{label}'",
                "description": f"Verify client-side handling when an invalid email string is entered into '{label}'.",
                "preconditions": f"Webpage {url} is loaded.",
                "test_steps": [
                    f"Locate '{selector}'",
                    "Enter invalid email 'invalid-email-format'",
                    "Attempt submission or blur field",
                ],
                "test_data": "invalid-email-format",
                "expected_result": "Inferred: Browser or UI indicates invalid email format and prevents invalid submission.",
                "priority": "High",
                "category": "Negative",
                "related_element_id": el.get("id"),
                "related_element_label": label,
                "generation_reason": "Email fields require negative format validation.",
                "confidence_level": "High",
                "assumptions": "Assumes type='email' or custom client validation is enforced.",
                "is_inferred": True,
            }
        )
    elif etype == "password_field":
        cases.append(
            {
                "scenario": f"Mask characters and accept synthetic password in '{label}'",
                "description": f"Verify that password field '{label}' masks typed input and accepts synthetic credentials.",
                "preconditions": f"Webpage {url} is loaded.",
                "test_steps": [
                    f"Locate password field '{selector}'",
                    "Verify input type is 'password'",
                    "Enter synthetic sample password 'ExampleStrong#2026!'",
                ],
                "test_data": "ExampleStrong#2026!",
                "expected_result": "Characters are visually masked and input value length matches entered text.",
                "priority": "High",
                "category": "Positive",
                "related_element_id": el.get("id"),
                "related_element_label": label,
                "generation_reason": f"Detected password input '{selector}'.",
                "confidence_level": "High",
                "assumptions": "Uses synthetic sample string only; server password policy is not inferred.",
                "is_inferred": True,
            }
        )
        cases.append(
            {
                "scenario": f"Handle whitespace-only or empty input in password field '{label}'",
                "description": "Test boundary behavior when submitting empty or whitespace-only password input.",
                "preconditions": f"Webpage {url} is loaded.",
                "test_steps": [
                    f"Locate '{selector}'",
                    "Enter whitespace string '     '",
                    "Observe validation cue or submission block",
                ],
                "test_data": "'     ' (5 spaces)",
                "expected_result": "Inferred: Whitespace-only password is flagged as invalid or rejected on submit.",
                "priority": "Medium",
                "category": "Edge",
                "related_element_id": el.get("id"),
                "related_element_label": label,
                "generation_reason": "Password fields are high-risk targets for whitespace edge cases.",
                "confidence_level": "Medium",
                "assumptions": "Inferred expected validation; actual backend policy requires server verification.",
                "is_inferred": True,
            }
        )
    elif etype == "search_field":
        cases.append(
            {
                "scenario": f"Execute valid search query via '{label}'",
                "description": f"Verify search input '{label}' accepts keywords and initiates search behavior.",
                "preconditions": f"Webpage {url} is loaded.",
                "test_steps": [
                    f"Focus search input '{selector}'",
                    "Enter search keyword 'documentation'",
                    "Press Enter or click adjacent search trigger",
                ],
                "test_data": "documentation",
                "expected_result": "Inferred: Page updates results or navigates to search query state without errors.",
                "priority": "High",
                "category": "Positive",
                "related_element_id": el.get("id"),
                "related_element_label": label,
                "generation_reason": f"Detected search input '{selector}'.",
                "confidence_level": "High",
                "assumptions": "Assumes search triggers either navigation or live client filtering.",
                "is_inferred": True,
            }
        )
        cases.append(
            {
                "scenario": f"Handle special characters and excessive length in search '{label}'",
                "description": "Verify UI stability when special characters or 256+ char strings are entered into search.",
                "preconditions": f"Webpage {url} is loaded.",
                "test_steps": [
                    f"Focus '{selector}'",
                    "Enter special characters '<script>test</script> & %20' followed by 260 characters",
                    "Trigger search",
                ],
                "test_data": "<script>test</script>_" + ("x" * 240),
                "expected_result": "Inferred: Input is safely escaped/handled with no unhandled JS exception or broken layout.",
                "priority": "Medium",
                "category": "Edge",
                "related_element_id": el.get("id"),
                "related_element_label": label,
                "generation_reason": "Search boxes must safely sanitize special characters and long inputs.",
                "confidence_level": "Medium",
                "assumptions": "Tests client resilience only without claiming server-side XSS vulnerability.",
                "is_inferred": True,
            }
        )
    elif etype in ("input_field", "textarea"):
        cases.append(
            {
                "scenario": f"Accept valid text input in '{label}'",
                "description": f"Verify standard text entry works properly in '{label}'.",
                "preconditions": f"Webpage {url} is loaded.",
                "test_steps": [f"Click '{selector}'", "Type 'Sample QA Input 123'", "Verify entered value persists"],
                "test_data": "Sample QA Input 123",
                "expected_result": "Input value updates accurately and remains editable.",
                "priority": "High" if required else "Medium",
                "category": "Positive",
                "related_element_id": el.get("id"),
                "related_element_label": label,
                "generation_reason": f"Detected {etype} '{selector}'.",
                "confidence_level": "High",
                "assumptions": "Standard interactive text entry expected.",
                "is_inferred": False,
            }
        )
        if required or include_extra:
            cases.append(
                {
                    "scenario": f"Validate empty required input handling for '{label}'",
                    "description": f"Verify behavior when '{label}' is left empty before form submission.",
                    "preconditions": f"Webpage {url} is loaded.",
                    "test_steps": [f"Ensure '{selector}' is empty", "Attempt parent form submission"],
                    "test_data": "(empty string)",
                    "expected_result": "Inferred: Client validation prompts user to fill required field." if required else "Inferred: Optional field allows submission or shows explicit field validation.",
                    "priority": "High" if required else "Low",
                    "category": "Negative",
                    "related_element_id": el.get("id"),
                    "related_element_label": label,
                    "generation_reason": "Required status or field boundary testing.",
                    "confidence_level": "Medium",
                    "assumptions": "Inferred from HTML required attribute or standard form UX.",
                    "is_inferred": True,
                }
            )
    elif etype in ("button", "submit_button"):
        cases.append(
            {
                "scenario": f"Verify '{label}' button click interaction",
                "description": f"Confirm '{label}' ({selector}) is enabled, clickable, and responds without console errors.",
                "preconditions": f"Webpage {url} is loaded and '{selector}' is visible.",
                "test_steps": [f"Locate '{selector}'", "Verify button is visible and enabled", "Click button"],
                "test_data": "Click event",
                "expected_result": "Inferred: Button triggers expected UI action, state change, or form submission without JS errors.",
                "priority": "High" if etype == "submit_button" else "Medium",
                "category": "Functional",
                "related_element_id": el.get("id"),
                "related_element_label": label,
                "generation_reason": f"Interactive {etype} detected in DOM.",
                "confidence_level": "High",
                "assumptions": "Specific business outcome depends on application state.",
                "is_inferred": True,
            }
        )
    elif etype == "dropdown":
        cases.append(
            {
                "scenario": f"Select options from dropdown '{label}'",
                "description": f"Verify user can open and change selected option in '{label}'.",
                "preconditions": f"Webpage {url} is loaded.",
                "test_steps": [f"Locate select element '{selector}'", "Inspect available options", "Select a non-default option"],
                "test_data": "Second available option index",
                "expected_result": "Selected value updates cleanly in UI.",
                "priority": "Medium",
                "category": "Functional",
                "related_element_id": el.get("id"),
                "related_element_label": label,
                "generation_reason": f"Detected <select> dropdown '{selector}'.",
                "confidence_level": "High",
                "assumptions": "Assumes dropdown has at least two selectable options.",
                "is_inferred": True,
            }
        )
    elif etype in ("checkbox", "radio_button"):
        cases.append(
            {
                "scenario": f"Toggle {etype.replace('_', ' ')} '{label}'",
                "description": f"Verify '{label}' changes checked state accurately on click and keyboard spacebar.",
                "preconditions": f"Webpage {url} is loaded.",
                "test_steps": [f"Locate '{selector}'", "Click element to toggle state", "Verify checked property changes"],
                "test_data": "Toggle action",
                "expected_result": "Checked state toggles reliably on user activation.",
                "priority": "Medium",
                "category": "Functional",
                "related_element_id": el.get("id"),
                "related_element_label": label,
                "generation_reason": f"Detected {etype} control.",
                "confidence_level": "High",
                "assumptions": "Standard native or ARIA toggle control behavior.",
                "is_inferred": False,
            }
        )
    elif etype == "form":
        cases.append(
            {
                "scenario": f"Prevent empty submission on form '{label}'",
                "description": f"Verify form '{selector}' does not submit invalid empty state when required fields are blank.",
                "preconditions": f"Webpage {url} is loaded.",
                "test_steps": [f"Locate form '{selector}'", "Leave inputs empty", "Trigger form submit"],
                "test_data": "Empty form payload",
                "expected_result": "Inferred: Validation blocks submission or highlights missing inputs.",
                "priority": "High",
                "category": "Negative",
                "related_element_id": el.get("id"),
                "related_element_label": label,
                "generation_reason": f"Detected <form> container '{selector}'.",
                "confidence_level": "Medium",
                "assumptions": "Inferred client validation; backend validation must be verified independently.",
                "is_inferred": True,
            }
        )
    elif etype == "nav_link":
        href = (el.get("attributes") or {}).get("href", "")
        cases.append(
            {
                "scenario": f"Verify navigation link '{label}' routes cleanly",
                "description": f"Ensure navigation link '{label}' ({href}) resolves without 4xx/5xx error.",
                "preconditions": f"Webpage {url} is loaded.",
                "test_steps": [f"Locate link '{selector}'", f"Verify href '{href}' is valid", "Navigate to destination and check HTTP status"],
                "test_data": str(href),
                "expected_result": "Destination loads successfully with HTTP < 400 or scrolls cleanly to in-page anchor.",
                "priority": "Medium",
                "category": "Functional",
                "related_element_id": el.get("id"),
                "related_element_label": label,
                "generation_reason": f"Detected navigation link '{label}'.",
                "confidence_level": "High",
                "assumptions": "Assumes public destination link.",
                "is_inferred": True,
            }
        )

    return cases


def _deterministic_generate_cases(page_info: dict[str, Any], interactive: list[dict[str, Any]]) -> list[dict[str, Any]]:
    cases: list[dict[str, Any]] = []
    # Prioritize forms, inputs, buttons, dropdowns first, then sample nav links
    priority_types = {
        "form": 0,
        "email_field": 1,
        "password_field": 2,
        "search_field": 3,
        "input_field": 4,
        "textarea": 5,
        "dropdown": 6,
        "checkbox": 7,
        "radio_button": 8,
        "submit_button": 9,
        "button": 10,
        "nav_link": 11,
    }
    ordered = sorted(interactive, key=lambda e: priority_types.get(e.get("element_type", ""), 99))

    nav_count = 0
    for el in ordered:
        if el.get("element_type") == "nav_link":
            nav_count += 1
            if nav_count > 6:
                continue
        cases.extend(_build_cases_for_element(page_info, el))
        if len(cases) >= 24:
            break

    # Always include at least one edge case on page viewport / special input if none generated
    if not any(c["category"] == "Edge" for c in cases) and ordered:
        first_el = ordered[0]
        cases.append(
            {
                "scenario": f"Verify boundary-length input & special character resilience on '{first_el.get('element_name')}'",
                "description": "Edge case verifying UI remains responsive when interacting with boundary text or repeated activations.",
                "preconditions": f"Webpage {page_info.get('url')} is loaded.",
                "test_steps": [
                    f"Locate '{first_el.get('selector')}'",
                    "Perform boundary-length or rapid-focus interaction",
                    "Inspect layout and console for errors",
                ],
                "test_data": "Boundary string (255 chars): " + ("A" * 30) + "...",
                "expected_result": "Inferred: Page remains stable with zero uncaught runtime exceptions.",
                "priority": "Low",
                "category": "Edge",
                "related_element_id": first_el.get("id"),
                "related_element_label": first_el.get("element_name"),
                "generation_reason": "Ensures edge-case resilience coverage.",
                "confidence_level": "Medium",
                "assumptions": "Client-side stability check.",
                "is_inferred": True,
            }
        )

    return cases


def detect_duplicate_test_cases(test_cases: list[dict[str, Any]], threshold: float = 0.72) -> list[dict[str, Any]]:
    """Compare test cases using sequence similarity and token overlap to find duplicate candidates."""
    duplicates: list[dict[str, Any]] = []
    n = len(test_cases)
    for i in range(n):
        for j in range(i + 1, n):
            a = test_cases[i]
            b = test_cases[j]
            text_a = f"{a.get('scenario', '')} {a.get('description', '')}".lower()
            text_b = f"{b.get('scenario', '')} {b.get('description', '')}".lower()
            seq_sim = SequenceMatcher(None, text_a, text_b).ratio()
            words_a = set(text_a.split())
            words_b = set(text_b.split())
            jaccard = len(words_a & words_b) / len(words_a | words_b) if (words_a | words_b) else 0.0
            combined = round((seq_sim * 0.6 + jaccard * 0.4), 3)
            if combined >= threshold:
                duplicates.append(
                    {
                        "original_id": a["id"],
                        "original_code": a["case_code"],
                        "original_scenario": a["scenario"],
                        "duplicate_id": b["id"],
                        "duplicate_code": b["case_code"],
                        "duplicate_scenario": b["scenario"],
                        "similarity_score": round(combined * 100, 1),
                        "suggested_action": "Merge tester notes and remove redundant scenario.",
                    }
                )
    return duplicates


def generate_synthetic_test_data(elements: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Generate strictly synthetic test data tailored to detected form/input types."""
    items: list[dict[str, Any]] = [
        {
            "category": "Valid Email",
            "field_name": "email",
            "sample_value": "synthetic.tester@example.org",
            "description": "RFC-compliant synthetic email address on reserved example.org domain.",
            "is_synthetic": True,
        },
        {
            "category": "Invalid Email",
            "field_name": "email",
            "sample_value": "not-an-email@@example",
            "description": "Malformed email address for negative format validation.",
            "is_synthetic": True,
        },
        {
            "category": "Strong Password (Synthetic)",
            "field_name": "password",
            "sample_value": "SyntheticQA#2026!Test",
            "description": "Synthetic complex password example (16+ chars, mixed case, digit, symbol). Never a real credential.",
            "is_synthetic": True,
        },
        {
            "category": "Weak Password (Synthetic)",
            "field_name": "password",
            "sample_value": "12345",
            "description": "Synthetic short/weak password example for negative policy checks.",
            "is_synthetic": True,
        },
        {
            "category": "Empty Value",
            "field_name": "required_field",
            "sample_value": "",
            "description": "Blank value to verify required field validation prompts.",
            "is_synthetic": True,
        },
        {
            "category": "Whitespace Only",
            "field_name": "text_input",
            "sample_value": "     ",
            "description": "Spaces-only input to test trimming and blank validation.",
            "is_synthetic": True,
        },
        {
            "category": "Boundary Length (256 chars)",
            "field_name": "text_input",
            "sample_value": "QA_" + ("X" * 253),
            "description": "256-character string to test maxLength truncation or layout overflow.",
            "is_synthetic": True,
        },
        {
            "category": "Special Characters",
            "field_name": "search_or_text",
            "sample_value": "Test & Demo <tag> \"quotes\" 'single' %20 / \\",
            "description": "Special character payload to test safe encoding and rendering.",
            "is_synthetic": True,
        },
    ]

    # Add element-specific synthetic suggestions if dropdowns or search fields exist
    for el in elements[:20]:
        if el.get("element_type") == "search_field":
            items.append(
                {
                    "category": "Search Keyword",
                    "field_name": el.get("element_name") or "search",
                    "sample_value": "getting started guide",
                    "description": f"Synthetic query for search element '{el.get('selector')}'.",
                    "is_synthetic": True,
                }
            )
            break

    return items


def discover_api_scenarios(
    url: str,
    elements: list[dict[str, Any]],
    api_links: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """
    Generate suggested API test scenarios strictly from publicly observed webpage references
    (forms with action/method or linked API documentation). Never scans undisclosed endpoints.
    """
    scenarios: list[dict[str, Any]] = []

    for link in api_links[:8]:
        href = link.get("href", "")
        text = link.get("text") or href
        scenarios.append(
            {
                "endpoint": href,
                "http_method": "GET",
                "source_reference": f"Linked documentation: {text}",
                "request_params": ["Accept: application/json"],
                "expected_status_codes": [200, 400, 401],
                "scenario_title": f"Inspect documented API reference '{text[:60]}'",
                "validation_notes": "Review documented schema, query parameter validation, and standard HTTP status responses (read-only verification).",
            }
        )

    for el in elements:
        if el.get("element_type") == "form":
            attrs = el.get("attributes") or {}
            action = attrs.get("action") or url
            method = str(attrs.get("method") or "GET").upper()
            scenarios.append(
                {
                    "endpoint": str(action)[:500],
                    "http_method": method if method in ("GET", "POST") else "GET",
                    "source_reference": f"HTML <form> '{el.get('selector')}'",
                    "request_params": ["Observed form input fields"],
                    "expected_status_codes": [200, 302, 400, 422],
                    "scenario_title": f"Validate {method} submission schema for form '{el.get('element_name')}'",
                    "validation_notes": "Verify input validation status codes (400/422) on malformed payloads only against authorized test environments.",
                }
            )

    if not scenarios:
        scenarios.append(
            {
                "endpoint": url,
                "http_method": "GET",
                "source_reference": "Primary page HTTP response",
                "request_params": ["User-Agent", "Accept: text/html"],
                "expected_status_codes": [200, 301, 304],
                "scenario_title": "Verify primary webpage GET availability and response headers",
                "validation_notes": "Confirm HTTP 200 OK, caching headers, and safe security response headers without state mutation.",
            }
        )

    return scenarios[:15]


def predict_potential_bugs(
    elements: list[dict[str, Any]],
    accessibility_issues: list[dict[str, Any]],
    visual_issues: list[dict[str, Any]],
    test_cases: list[dict[str, Any]],
    execution_results: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """
    Identify potential defect areas from observable DOM evidence, heuristic findings,
    and actual test execution results. Clearly labeled as predictions, never fabricated confirmed bugs.
    """
    predictions: list[dict[str, Any]] = []

    # 1. Actual failed test executions (real evidence)
    for res in execution_results:
        if res.get("execution_status") in ("Fail", "Error"):
            predictions.append(
                {
                    "potential_issue": f"Execution failure observed in Test Case #{res.get('test_case_id')}",
                    "related_element": "Executed scenario target",
                    "risk_level": "High",
                    "explanation": f"Actual test execution recorded status '{res.get('execution_status')}': {str(res.get('actual_result') or '')[:180]}",
                    "suggested_test": "Re-run failed Playwright script with trace enabled and inspect console/network logs.",
                    "evidence_source": "test_execution_result",
                }
            )

    # 2. Form validation prediction
    forms = [e for e in elements if e.get("element_type") == "form"]
    inputs = [e for e in elements if e.get("element_type") in ("input_field", "email_field", "password_field")]
    unrequired_inputs = [i for i in inputs if not i.get("required")]
    if forms and unrequired_inputs:
        predictions.append(
            {
                "potential_issue": "Potential Missing Client-Side Required Field Validation",
                "related_element": unrequired_inputs[0].get("selector"),
                "risk_level": "Medium",
                "explanation": f"{len(unrequired_inputs)} input control(s) lack HTML 'required' attributes; empty submissions may reach backend unexpectedly.",
                "suggested_test": "Submit parent form with blank fields and verify clear validation feedback.",
                "evidence_source": "predictive_heuristic",
            }
        )

    # 3. Password / email edge prediction
    pw_fields = [e for e in elements if e.get("element_type") == "password_field"]
    for pw in pw_fields[:2]:
        attrs = pw.get("attributes") or {}
        if not attrs.get("minlength") and not attrs.get("pattern"):
            predictions.append(
                {
                    "potential_issue": "Unconstrained Password Input Attributes",
                    "related_element": pw.get("selector"),
                    "risk_level": "Medium",
                    "explanation": "Password field lacks observable minlength or pattern attributes; client-side feedback on weak passwords may be absent.",
                    "suggested_test": "Test empty, whitespace-only, and 1-character password submissions.",
                    "evidence_source": "predictive_heuristic",
                }
            )

    # 4. Visual & accessibility risk correlation
    high_visual = [v for v in visual_issues if v.get("severity") == "High"]
    if high_visual:
        predictions.append(
            {
                "potential_issue": "Layout Overlap or Broken Asset Risk",
                "related_element": high_visual[0].get("location"),
                "risk_level": "High",
                "explanation": high_visual[0].get("issue_description"),
                "suggested_test": "Inspect rendered element at Desktop and Mobile viewports and verify network asset status.",
                "evidence_source": "visual_heuristic",
            }
        )

    crit_a11y = [a for a in accessibility_issues if a.get("severity") in ("Critical", "High")]
    if crit_a11y:
        predictions.append(
            {
                "potential_issue": "Assistive Technology & Keyboard Interaction Barrier",
                "related_element": crit_a11y[0].get("affected_element"),
                "risk_level": "High",
                "explanation": crit_a11y[0].get("explanation"),
                "suggested_test": "Verify keyboard Tab navigation and screen-reader accessible name resolution.",
                "evidence_source": "accessibility_heuristic",
            }
        )

    # 5. Uncovered interactive controls
    covered_ids = {tc.get("related_element_id") for tc in test_cases if tc.get("related_element_id")}
    uncovered_interactive = [e for e in elements if e.get("is_eligible_for_coverage") and e.get("id") not in covered_ids]
    if uncovered_interactive:
        predictions.append(
            {
                "potential_issue": f"Untested Interactive Controls ({len(uncovered_interactive)} elements)",
                "related_element": uncovered_interactive[0].get("selector"),
                "risk_level": "Low",
                "explanation": "Detected interactive elements without mapped test cases may harbor untested UI edge behaviors.",
                "suggested_test": "Use Coverage Analyzer to generate targeted test cases for uncovered elements.",
                "evidence_source": "coverage_gap",
            }
        )

    return predictions[:20]
