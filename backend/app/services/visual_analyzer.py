"""Visual heuristic analyzer and screenshot diff comparison."""

from __future__ import annotations

from pathlib import Path
from typing import Any
from PIL import Image, ImageChops

from app.config import SCREENSHOTS_DIR


def analyze_visual_heuristics(
    elements: list[dict[str, Any]],
    browser_heuristics: list[dict[str, Any]],
    screenshot_path: str | None,
) -> list[dict[str, Any]]:
    """
    Combine browser-measured layout heuristics and element-level visual checks.
    All findings are explicitly marked as visual heuristics (not verified defects).
    """
    findings: list[dict[str, Any]] = []

    for h in browser_heuristics:
        findings.append(
            {
                "issue_description": h.get("description", "Visual layout anomaly detected."),
                "location": h.get("location", "Page viewport"),
                "severity": h.get("severity", "Medium"),
                "heuristic_type": h.get("type", "visual_heuristic"),
                "is_verified_defect": False,
                "suggested_improvement": h.get("suggestion", "Inspect layout spacing and responsive CSS."),
                "screenshot_path": screenshot_path,
            }
        )

    # Check missing visible labels on visible inputs
    for el in elements:
        if el.get("element_type") in ("input_field", "email_field", "password_field", "search_field"):
            attrs = el.get("attributes") or {}
            if el.get("is_visible") and not el.get("placeholder") and not attrs.get("aria-label") and not el.get("accessible_name"):
                findings.append(
                    {
                        "issue_description": f"Visible input '{el.get('selector')}' has no visible label or placeholder cue.",
                        "location": el.get("selector") or "Form input",
                        "severity": "Medium",
                        "heuristic_type": "missing_visible_label",
                        "is_verified_defect": False,
                        "suggested_improvement": "Add a clear visible <label> or descriptive placeholder text.",
                        "screenshot_path": screenshot_path,
                    }
                )

    # Check tiny clickable targets (mobile/desktop usability heuristic)
    for el in elements:
        bbox = el.get("bounding_box") or {}
        if el.get("element_type") in ("button", "submit_button") and el.get("is_visible"):
            w = bbox.get("width", 0)
            h = bbox.get("height", 0)
            if 0 < w < 24 or 0 < h < 24:
                findings.append(
                    {
                        "issue_description": f"Interactive button '{el.get('element_name')}' has compact dimensions ({w}x{h}px).",
                        "location": el.get("selector") or "Button",
                        "severity": "Low",
                        "heuristic_type": "small_tap_target",
                        "is_verified_defect": False,
                        "suggested_improvement": "Ensure interactive buttons meet comfortable touch/click target sizing (>= 36x36px).",
                        "screenshot_path": screenshot_path,
                    }
                )

    return findings[:25]


def compare_screenshots(prev_rel_path: str | None, curr_rel_path: str | None) -> dict[str, Any]:
    """Compare two stored screenshots using Pillow and return pixel difference metrics."""
    if not prev_rel_path or not curr_rel_path:
        return {"compared": False, "reason": "Both previous and current screenshots are required."}

    prev_file = SCREENSHOTS_DIR / Path(prev_rel_path).name
    curr_file = SCREENSHOTS_DIR / Path(curr_rel_path).name
    if not prev_file.exists() or not curr_file.exists():
        return {"compared": False, "reason": "Screenshot file not found on disk."}

    try:
        img1 = Image.open(prev_file).convert("RGB")
        img2 = Image.open(curr_file).convert("RGB")
        if img1.size != img2.size:
            img2 = img2.resize(img1.size)

        diff = ImageChops.difference(img1, img2)
        pixels = list(diff.getdata())
        changed_pixels = sum(1 for r, g, b in pixels if (r + g + b) > 30)
        total_pixels = len(pixels) or 1
        diff_pct = round((changed_pixels / total_pixels) * 100, 2)

        diff_filename = f"diff_{prev_file.stem}_vs_{curr_file.stem}.png"
        diff.save(SCREENSHOTS_DIR / diff_filename)

        return {
            "compared": True,
            "previous_screenshot": prev_rel_path,
            "current_screenshot": curr_rel_path,
            "diff_screenshot": f"/api/screenshots/{diff_filename}",
            "changed_pixel_percentage": diff_pct,
            "summary": f"{diff_pct}% visual pixel delta detected between sessions.",
        }
    except Exception as exc:
        return {"compared": False, "reason": f"Image comparison failed: {exc}"}
