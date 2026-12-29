"""Intelligent webpage element detection combining live DOM metrics and BeautifulSoup."""

from __future__ import annotations

import hashlib
import json
from typing import Any
from bs4 import BeautifulSoup


def _build_css_selector(tag: str, attrs: dict[str, Any], index_hint: int = 0) -> tuple[str, list[str]]:
    """Build primary stable CSS selector and alternative selectors."""
    alternatives: list[str] = []
    el_id = attrs.get("id")
    name = attrs.get("name")
    data_testid = attrs.get("data-testid") or attrs.get("data-test") or attrs.get("data-cy")
    aria_label = attrs.get("aria-label")
    placeholder = attrs.get("placeholder")
    el_type = attrs.get("type")

    if data_testid:
        alternatives.append(f'{tag}[data-testid="{data_testid}"]')
    if el_id:
        alternatives.append(f"#{el_id}")
    if name:
        alternatives.append(f'{tag}[name="{name}"]')
    if aria_label:
        safe_aria = str(aria_label).replace('"', '\\"')
        alternatives.append(f'{tag}[aria-label="{safe_aria}"]')
    if placeholder:
        safe_ph = str(placeholder).replace('"', '\\"')
        alternatives.append(f'{tag}[placeholder="{safe_ph}"]')
    if el_type and tag == "input":
        alternatives.append(f'input[type="{el_type}"]')

    classes = attrs.get("class")
    if isinstance(classes, list) and classes:
        clean_classes = [c for c in classes if c and not c.startswith("js-")][:2]
        if clean_classes:
            alternatives.append(f"{tag}.{'.'.join(clean_classes)}")

    primary = alternatives[0] if alternatives else f"{tag}:nth-of-type({index_hint + 1})"
    deduped = []
    for s in alternatives:
        if s not in deduped:
            deduped.append(s)
    return primary, deduped[1:] if len(deduped) > 1 else []


def _classify_element(tag_name: str, attrs: dict[str, Any], parent_nav: bool = False) -> str:
    tag = tag_name.lower()
    input_type = str(attrs.get("type", "text")).lower()
    role = str(attrs.get("role", "")).lower()
    name_attr = str(attrs.get("name", "")).lower()
    id_attr = str(attrs.get("id", "")).lower()
    placeholder = str(attrs.get("placeholder", "")).lower()
    aria_label = str(attrs.get("aria-label", "")).lower()

    if tag == "form":
        return "form"
    if tag == "textarea":
        return "textarea"
    if tag == "select":
        return "dropdown"
    if tag == "img":
        return "image"
    if tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
        return "heading"
    if tag == "label":
        return "label"
    if tag == "a":
        return "nav_link" if parent_nav or role == "menuitem" else "nav_link"
    if tag == "button" or role == "button":
        if input_type == "submit":
            return "submit_button"
        return "button"
    if tag == "input":
        if input_type == "submit":
            return "submit_button"
        if input_type == "button" or input_type == "reset":
            return "button"
        if input_type == "checkbox":
            return "checkbox"
        if input_type == "radio":
            return "radio_button"
        if input_type == "email" or "email" in name_attr or "email" in id_attr or "email" in placeholder:
            return "email_field"
        if input_type == "password" or "pass" in name_attr or "password" in placeholder:
            return "password_field"
        if (
            input_type == "search"
            or "search" in name_attr
            or "search" in id_attr
            or "search" in placeholder
            or "search" in aria_label
        ):
            return "search_field"
        if input_type == "hidden":
            return "hidden_input"
        return "input_field"
    return tag


def extract_elements_from_html(
    html_content: str,
    live_elements: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """
    Parse HTML using BeautifulSoup and merge with live Playwright DOM measurements
    to produce rich detected element records.
    """
    soup = BeautifulSoup(html_content or "", "lxml")
    live_by_key: dict[str, dict[str, Any]] = {}
    if live_elements:
        for item in live_elements:
            key = f"{item.get('tag', '')}|{item.get('id', '')}|{item.get('name', '')}|{item.get('text', '')[:40]}"
            live_by_key[key] = item

    target_tags = [
        "form",
        "input",
        "button",
        "select",
        "textarea",
        "a",
        "img",
        "h1",
        "h2",
        "h3",
        "h4",
        "h5",
        "h6",
        "label",
    ]

    # Build map of label[for] -> label text
    label_map: dict[str, str] = {}
    for lbl in soup.find_all("label"):
        for_attr = lbl.get("for")
        lbl_text = lbl.get_text(" ", strip=True)
        if for_attr and lbl_text:
            label_map[str(for_attr)] = lbl_text

    results: list[dict[str, Any]] = []
    tag_counters: dict[str, int] = {}

    for node in soup.find_all(target_tags):
        tag_name = node.name.lower()
        attrs = dict(node.attrs or {})
        in_nav = bool(node.find_parent("nav") or node.find_parent("header"))
        el_type = _classify_element(tag_name, attrs, parent_nav=in_nav)
        if el_type == "hidden_input":
            continue

        idx = tag_counters.get(tag_name, 0)
        tag_counters[tag_name] = idx + 1

        el_id = str(attrs.get("id")) if attrs.get("id") else None
        el_name = str(attrs.get("name")) if attrs.get("name") else None
        placeholder = str(attrs.get("placeholder")) if attrs.get("placeholder") else None
        text_content = node.get_text(" ", strip=True)[:160]

        # True accessible name resolution (excludes raw id/name attributes)
        accessible_name = (
            attrs.get("aria-label")
            or (label_map.get(el_id) if el_id else None)
            or attrs.get("alt")
            or attrs.get("title")
            or (text_content if tag_name in ("a", "button", "label", "h1", "h2", "h3", "h4", "h5", "h6") else None)
        )
        if isinstance(accessible_name, list):
            accessible_name = " ".join(str(x) for x in accessible_name)
        accessible_name = str(accessible_name).strip()[:250] if accessible_name else None

        display_name = (
            el_name
            or accessible_name
            or placeholder
            or el_id
            or f"{tag_name}_{idx + 1}"
        )
        display_name = str(display_name).strip()[:200]

        primary_selector, alt_selectors = _build_css_selector(tag_name, attrs, idx)
        required = ("required" in attrs) or (str(attrs.get("aria-required", "")).lower() == "true")

        # Match live Playwright bounding box & visibility
        lookup_key = f"{tag_name}|{el_id or ''}|{el_name or ''}|{text_content[:40]}"
        live_info = live_by_key.get(lookup_key, {})

        # Clean serializable attributes (never keep huge inline scripts or sensitive values)
        safe_attrs: dict[str, Any] = {}
        for k, v in attrs.items():
            if k.lower().startswith("on"):
                continue
            if k.lower() == "value" and el_type == "password_field":
                continue
            if isinstance(v, list):
                safe_attrs[k] = " ".join(str(i) for i in v)[:300]
            else:
                safe_attrs[k] = str(v)[:300]

        if text_content and tag_name in ("a", "button", "label", "h1", "h2", "h3", "h4", "h5", "h6"):
            safe_attrs["text"] = text_content

        eligible_types = {
            "input_field",
            "email_field",
            "password_field",
            "button",
            "submit_button",
            "checkbox",
            "radio_button",
            "dropdown",
            "search_field",
            "form",
            "nav_link",
            "textarea",
        }

        results.append(
            {
                "element_type": el_type,
                "element_name": display_name,
                "html_tag": tag_name,
                "element_id": el_id,
                "placeholder": placeholder,
                "required": required,
                "accessible_name": accessible_name,
                "selector": live_info.get("selector") or primary_selector,
                "alternative_selectors": alt_selectors,
                "attributes": safe_attrs,
                "bounding_box": live_info.get("bounding_box"),
                "is_visible": live_info.get("is_visible", True),
                "is_eligible_for_coverage": el_type in eligible_types,
            }
        )

        # Cap at 250 elements per page for UI/DB responsiveness while preserving interactive elements first
        if len(results) >= 250:
            break

    return results


def compute_dom_fingerprint(elements: list[dict[str, Any]]) -> tuple[str, list[dict[str, Any]]]:
    """Create deterministic DOM hash and element fingerprints for change detection."""
    fingerprint_items = []
    for el in elements:
        fingerprint_items.append(
            {
                "type": el.get("element_type"),
                "tag": el.get("html_tag"),
                "id": el.get("element_id"),
                "name": el.get("element_name"),
                "selector": el.get("selector"),
                "accessible_name": el.get("accessible_name"),
                "href": (el.get("attributes") or {}).get("href"),
                "required": el.get("required"),
            }
        )
    serialized = json.dumps(fingerprint_items, sort_keys=True)
    dom_hash = hashlib.sha256(serialized.encode("utf-8")).hexdigest()
    return dom_hash, fingerprint_items
