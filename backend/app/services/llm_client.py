"""Configurable LLM client supporting OpenAI, OpenAI-compatible, Gemini, and explicit Mock fallback."""

from __future__ import annotations

import json
import logging
import re
from typing import Any

import httpx

from app.config import settings

logger = logging.getLogger(__name__)


class LLMClient:
    """Unified async LLM client with structured JSON extraction and explicit fallback."""

    def get_runtime_config(self) -> dict[str, Any]:
        provider = (settings.LLM_PROVIDER or "mock").lower()
        has_key = bool(settings.LLM_API_KEY and settings.LLM_API_KEY.strip())
        active_mode = "live" if (provider != "mock" and has_key) else "mock"
        return {
            "provider": provider,
            "model": settings.LLM_MODEL,
            "base_url": settings.LLM_BASE_URL,
            "has_api_key": has_key,
            "active_mode": active_mode,
        }

    def is_live_configured(self) -> bool:
        cfg = self.get_runtime_config()
        return cfg["active_mode"] == "live"

    async def complete_text(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.2,
    ) -> tuple[str | None, str]:
        """
        Call configured LLM API. Returns (response_text, mode_used).
        Returns (None, 'mock') if unconfigured or if API call fails gracefully.
        """
        if not self.is_live_configured():
            return None, "mock"

        provider = settings.LLM_PROVIDER.lower()
        api_key = settings.LLM_API_KEY.strip()
        timeout = settings.LLM_TIMEOUT_SECONDS

        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                if provider in ("openai", "openai_compatible"):
                    url = settings.LLM_BASE_URL.rstrip("/") + "/chat/completions"
                    resp = await client.post(
                        url,
                        headers={
                            "Authorization": f"Bearer {api_key}",
                            "Content-Type": "application/json",
                        },
                        json={
                            "model": settings.LLM_MODEL,
                            "temperature": temperature,
                            "messages": [
                                {"role": "system", "content": system_prompt},
                                {"role": "user", "content": user_prompt},
                            ],
                        },
                    )
                    resp.raise_for_status()
                    data = resp.json()
                    content = data["choices"][0]["message"]["content"]
                    return content, "live"

                if provider == "gemini":
                    model_name = settings.LLM_MODEL or "gemini-2.0-flash"
                    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={api_key}"
                    resp = await client.post(
                        url,
                        headers={"Content-Type": "application/json"},
                        json={
                            "systemInstruction": {"parts": [{"text": system_prompt}]},
                            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
                            "generationConfig": {"temperature": temperature},
                        },
                    )
                    resp.raise_for_status()
                    data = resp.json()
                    content = data["candidates"][0]["content"]["parts"][0]["text"]
                    return content, "live"
        except Exception as exc:
            logger.warning("LLM API request failed (%s), falling back to mock mode: %s", provider, exc)

        return None, "mock"

    async def complete_json(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.2,
    ) -> tuple[Any | None, str]:
        text, mode = await self.complete_text(
            system_prompt + "\nReturn ONLY valid JSON without markdown commentary.",
            user_prompt,
            temperature=temperature,
        )
        if not text:
            return None, mode
        cleaned = text.strip()
        match = re.search(r"```(?:json)?\s*([\s\S]*?)```", cleaned)
        if match:
            cleaned = match.group(1).strip()
        try:
            return json.loads(cleaned), mode
        except json.JSONDecodeError:
            logger.warning("Failed to parse JSON from LLM output.")
            return None, "mock"


llm_client = LLMClient()
