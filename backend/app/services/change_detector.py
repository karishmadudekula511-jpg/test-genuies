"""Website change detection, snapshot comparison, and self-healing selector suggestions."""

from __future__ import annotations

from difflib import SequenceMatcher
from typing import Any


def detect_snapshot_changes(
    previous_snapshot: dict[str, Any] | None,
    current_elements: list[dict[str, Any]],
    current_links: list[dict[str, Any]],
    existing_scripts: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """
    Compare previous analysis snapshot against current DOM elements and links.
    Generates change entries plus self-healing selector suggestions when selectors change.
    """
    if not previous_snapshot:
        return []

    prev_elements = previous_snapshot.get("elements_fingerprint") or []
    changes: list[dict[str, Any]] = []

    def key_for(item: dict[str, Any]) -> str:
        return f"{item.get('type') or item.get('element_type')}|{item.get('id') or item.get('element_id') or ''}|{item.get('name') or item.get('element_name') or ''}"

    prev_by_selector = {e.get("selector"): e for e in prev_elements if e.get("selector")}
    curr_by_selector = {e.get("selector"): e for e in current_elements if e.get("selector")}

    prev_keys = {key_for(e): e for e in prev_elements}
    curr_keys = {key_for(e): e for e in current_elements}

    # Removed or altered selectors
    for sel, prev_el in prev_by_selector.items():
        if sel not in curr_by_selector:
            # Try to find a likely replacement element in current_elements (self-healing!)
            best_match = None
            best_score = 0.0
            prev_label = str(prev_el.get("accessible_name") or prev_el.get("name") or sel)
            for curr_el in current_elements:
                if (curr_el.get("element_type") == prev_el.get("type")):
                    curr_label = str(curr_el.get("accessible_name") or curr_el.get("element_name") or curr_el.get("selector"))
                    score = SequenceMatcher(None, prev_label.lower(), curr_label.lower()).ratio()
                    if score > best_score:
                        best_score = score
                        best_match = curr_el

            if best_match and best_score >= 0.55:
                changes.append(
                    {
                        "change_type": "modified_attr",
                        "element_summary": f"Selector changed for {prev_el.get('type')} '{prev_label}'",
                        "previous_value": sel,
                        "current_value": best_match.get("selector"),
                        "suggested_test_update": f"Review test cases targeting '{sel}' and update selector reference.",
                        "healing_selector_suggestion": best_match.get("selector"),
                        "healing_reason": (
                            f"Previous selector '{sel}' was not found; matched '{best_match.get('selector')}' "
                            f"by element type ({best_match.get('element_type')}) and label similarity ({round(best_score * 100)}%)."
                        ),
                    }
                )
            else:
                changes.append(
                    {
                        "change_type": "removed",
                        "element_summary": f"Removed {prev_el.get('type')} '{prev_label}'",
                        "previous_value": sel,
                        "current_value": None,
                        "suggested_test_update": f"Mark related test cases for '{sel}' as needing review or archive.",
                        "healing_selector_suggestion": None,
                        "healing_reason": None,
                    }
                )
        else:
            curr_el = curr_by_selector[sel]
            prev_acc = (prev_el.get("accessible_name") or "").strip()
            curr_acc = (curr_el.get("accessible_name") or "").strip()
            if prev_acc != curr_acc:
                changes.append(
                    {
                        "change_type": "modified_label",
                        "element_summary": f"Label changed on '{sel}'",
                        "previous_value": prev_acc,
                        "current_value": curr_acc,
                        "suggested_test_update": f"Update expected label/text assertions from '{prev_acc}' to '{curr_acc}'.",
                        "healing_selector_suggestion": sel,
                        "healing_reason": "Selector remained stable; only accessible text changed.",
                    }
                )

    # Added components
    for sel, curr_el in curr_by_selector.items():
        if sel not in prev_by_selector:
            # Avoid duplicating ones already matched as modified_attr
            if not any(c.get("current_value") == sel for c in changes):
                changes.append(
                    {
                        "change_type": "added",
                        "element_summary": f"Added {curr_el.get('element_type')} '{curr_el.get('accessible_name') or curr_el.get('element_name') or sel}'",
                        "previous_value": None,
                        "current_value": sel,
                        "suggested_test_update": f"Generate new test coverage for newly added element '{sel}'.",
                        "healing_selector_suggestion": None,
                        "healing_reason": None,
                    }
                )

    # Link changes
    prev_links = {l.get("href") for l in (previous_snapshot.get("links_fingerprint") or []) if l.get("href")}
    curr_links = {l.get("href") for l in current_links if l.get("href")}
    for href in list(curr_links - prev_links)[:10]:
        changes.append(
            {
                "change_type": "modified_link",
                "element_summary": f"New navigation link detected: {href}",
                "previous_value": None,
                "current_value": href,
                "suggested_test_update": f"Verify navigation route '{href}' returns valid status and target content.",
                "healing_selector_suggestion": None,
                "healing_reason": None,
            }
        )

    return changes[:50]
