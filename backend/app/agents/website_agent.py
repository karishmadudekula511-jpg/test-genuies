"""Agent 1: Website Analysis Agent - understands webpage structure, purpose, and core functionality."""

from __future__ import annotations

from collections import Counter
from typing import Any

from app.services.llm_client import llm_client


async def run_website_analysis_agent(context: dict[str, Any]) -> dict[str, Any]:
    url = context["url"]
    title = context.get("page_title") or ""
    meta = context.get("meta_description") or ""
    elements = context.get("elements", [])
    excerpt = context.get("html_excerpt", "")[:1500]
    counts = Counter(e.get("element_type") for e in elements)

    logs = [
        f"Inspecting DOM structure for {url} ({len(elements)} detected elements).",
        f"Element breakdown: {dict(counts)}.",
    ]

    # Heuristic classification of page purpose
    text_blob = f"{title} {meta} {excerpt}".lower()
    functionalities: list[str] = []
    if counts.get("password_field") or "sign in" in text_blob or "login" in text_blob:
        functionalities.append("User Authentication / Sign-In")
    if counts.get("search_field") or "search" in text_blob:
        functionalities.append("Search & Content Discovery")
    if counts.get("form"):
        functionalities.append(f"Form Submission ({counts['form']} form container(s))")
    if counts.get("nav_link"):
        functionalities.append(f"Site Navigation ({counts['nav_link']} links)")
    if counts.get("dropdown") or counts.get("checkbox") or counts.get("radio_button"):
        functionalities.append("Interactive Selection Controls")
    if not functionalities:
        functionalities.append("Informational Content & Navigation")

    inferred_purpose = (
        f"Webpage '{title or url}' provides {', '.join(functionalities[:3]).lower()} "
        f"with {counts.get('form', 0)} form(s) and {counts.get('button', 0) + counts.get('submit_button', 0)} action trigger(s)."
    )

    ai_mode = "mock"
    if llm_client.is_live_configured():
        data, ai_mode = await llm_client.complete_json(
            "You are Agent 1 (Website Analysis Agent). Analyze the page metadata and element counts. "
            "Return JSON with keys: page_purpose (string), detected_functionalities (list of strings), structural_summary (string).",
            f"URL: {url}\nTitle: {title}\nMeta: {meta}\nCounts: {dict(counts)}\nExcerpt: {excerpt[:900]}",
        )
        if isinstance(data, dict) and data.get("page_purpose"):
            inferred_purpose = str(data["page_purpose"])
            if isinstance(data.get("detected_functionalities"), list):
                functionalities = [str(f) for f in data["detected_functionalities"][:8]]
            logs.append("Enriched page purpose analysis via configured LLM API.")

    if ai_mode == "mock":
        logs.append("Using deterministic structural analysis (Mock AI fallback mode).")

    return {
        "ai_mode": ai_mode,
        "page_purpose": inferred_purpose,
        "detected_functionalities": functionalities,
        "element_counts": dict(counts),
        "summary": f"Identified page purpose and {len(functionalities)} primary functional area(s).",
        "logs": logs,
    }
