"""Automated accessibility issue checker (non-WCAG-certification indicator scanner)."""

from __future__ import annotations

from typing import Any


def run_accessibility_checks(
    elements: list[dict[str, Any]],
    low_contrast_samples: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """
    Inspect detected elements and contrast samples to flag observable accessibility issues:
    - Missing image alt text
    - Missing accessible form labels
    - Missing button names
    - Heading hierarchy skips
    - Keyboard accessibility indicators
    - Measurable low color contrast
    """
    issues: list[dict[str, Any]] = []
    headings: list[int] = []

    for el in elements:
        el_type = el.get("element_type", "")
        tag = el.get("html_tag", "")
        attrs = el.get("attributes") or {}
        selector = el.get("selector") or tag
        acc_name = (el.get("accessible_name") or "").strip()

        if el_type == "image":
            alt = attrs.get("alt")
            if alt is None or str(alt).strip() == "":
                src = attrs.get("src", "unknown")
                issues.append(
                    {
                        "issue_title": "Missing Image Alt Attribute",
                        "affected_element": f"<img src='{str(src)[:80]}'>",
                        "selector": selector,
                        "severity": "High",
                        "rule_code": "A11Y-IMG-ALT",
                        "explanation": "Image element has no alt text, preventing screen readers from conveying its purpose.",
                        "suggested_fix": "Add a descriptive alt='...' attribute (or alt='' if purely decorative).",
                    }
                )

        if el_type in ("input_field", "email_field", "password_field", "search_field", "textarea", "dropdown", "checkbox", "radio_button"):
            has_label = bool(attrs.get("aria-label") or attrs.get("aria-labelledby") or (acc_name and acc_name != el.get("placeholder")))
            if not has_label:
                issues.append(
                    {
                        "issue_title": "Form Control Missing Accessible Label",
                        "affected_element": f"<{tag}> ({el.get('element_name') or selector})",
                        "selector": selector,
                        "severity": "High",
                        "rule_code": "A11Y-FORM-LABEL",
                        "explanation": "Form input relies solely on placeholder or lacks an associated <label> or aria-label.",
                        "suggested_fix": "Associate a <label for='...'> element or provide an explicit aria-label attribute.",
                    }
                )

        if el_type in ("button", "submit_button"):
            text_val = attrs.get("text", "")
            val_attr = attrs.get("value", "")
            if not (acc_name or text_val or val_attr):
                issues.append(
                    {
                        "issue_title": "Button Missing Accessible Name",
                        "affected_element": f"<{tag}> ({selector})",
                        "selector": selector,
                        "severity": "Critical",
                        "rule_code": "A11Y-BTN-NAME",
                        "explanation": "Interactive button has no visible text, aria-label, or title for assistive technologies.",
                        "suggested_fix": "Provide visible button text or an explicit aria-label describing the action.",
                    }
                )

        if el_type == "nav_link":
            href = attrs.get("href", "")
            if not acc_name:
                issues.append(
                    {
                        "issue_title": "Link Missing Descriptive Text",
                        "affected_element": f"<a href='{str(href)[:60]}'>",
                        "selector": selector,
                        "severity": "High",
                        "rule_code": "A11Y-LINK-TEXT",
                        "explanation": "Anchor link has no discernible text or aria-label.",
                        "suggested_fix": "Add meaningful link text or an aria-label inside the anchor element.",
                    }
                )
            elif acc_name.lower() in ("click here", "read more", "more", "here"):
                issues.append(
                    {
                        "issue_title": "Non-Descriptive Link Text",
                        "affected_element": f"<a> '{acc_name}'",
                        "selector": selector,
                        "severity": "Low",
                        "rule_code": "A11Y-LINK-GENERIC",
                        "explanation": f"Generic link text '{acc_name}' lacks context when read out of sequence by screen readers.",
                        "suggested_fix": "Replace generic text with specific destination wording or aria-label.",
                    }
                )

        if el_type == "heading" and tag.startswith("h") and len(tag) == 2 and tag[1].isdigit():
            headings.append(int(tag[1]))

        tabindex = attrs.get("tabindex")
        if tabindex is not None:
            try:
                if int(tabindex) > 0:
                    issues.append(
                        {
                            "issue_title": "Positive Tabindex Disrupts Keyboard Order",
                            "affected_element": f"<{tag}> (tabindex={tabindex})",
                            "selector": selector,
                            "severity": "Medium",
                            "rule_code": "A11Y-TABINDEX",
                            "explanation": "Using tabindex > 0 overrides natural DOM focus order and confuses keyboard users.",
                            "suggested_fix": "Use tabindex='0' or structure DOM elements in natural visual order.",
                        }
                    )
            except ValueError:
                pass

    # Check heading hierarchy
    if headings:
        if headings[0] != 1:
            issues.append(
                {
                    "issue_title": "Page Does Not Start With H1 Heading",
                    "affected_element": f"<h{headings[0]}>",
                    "selector": f"h{headings[0]}",
                    "severity": "Medium",
                    "rule_code": "A11Y-H1-MISSING",
                    "explanation": f"First detected heading is <h{headings[0]}> instead of <h1>.",
                    "suggested_fix": "Include a single primary <h1> heading near the top of main content.",
                }
            )
        for prev, curr in zip(headings, headings[1:]):
            if curr - prev > 1:
                issues.append(
                    {
                        "issue_title": "Skipped Heading Level Detected",
                        "affected_element": f"<h{prev}> -> <h{curr}>",
                        "selector": f"h{curr}",
                        "severity": "Medium",
                        "rule_code": "A11Y-HEADING-SKIP",
                        "explanation": f"Heading hierarchy jumps from <h{prev}> directly to <h{curr}>.",
                        "suggested_fix": f"Use sequential heading levels (e.g., <h{prev + 1}> before <h{curr}>).",
                    }
                )
                break

    # Color contrast samples
    for sample in low_contrast_samples or []:
        issues.append(
            {
                "issue_title": f"Low Color Contrast Indicator ({sample.get('ratio')}:1)",
                "affected_element": f"{sample.get('selector')} ('{sample.get('text', '')}')",
                "selector": sample.get("selector"),
                "severity": "Medium",
                "rule_code": "A11Y-CONTRAST",
                "explanation": (
                    f"Measured contrast ratio {sample.get('ratio')}:1 between {sample.get('color')} "
                    f"and {sample.get('background')} is below typical 4.5:1 readable threshold."
                ),
                "suggested_fix": "Increase foreground/background luminance contrast to at least 4.5:1 for normal text.",
            }
        )

    return issues[:40]
