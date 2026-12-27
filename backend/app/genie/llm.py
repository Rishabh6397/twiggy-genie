"""Minimal client for any OpenAI-compatible chat completions API with tool calling."""
import asyncio

import httpx

from app.config import settings


class LLMError(Exception):
    pass


def configured() -> bool:
    return bool(settings.llm_api_key)


async def chat(messages: list[dict], tools: list[dict]) -> dict:
    """One non-streaming completion. Returns the raw JSON: {"choices": [...], "usage": {...}}."""
    if not configured():
        raise LLMError("No LLM key is configured (set LLM_API_KEY or GEMINI_API_KEY).")
    url = settings.llm_base_url.rstrip("/") + "/chat/completions"
    payload = {
        "model": settings.llm_model,
        "messages": messages,
        "tools": tools,
        "tool_choice": "auto",
        "temperature": 0.2,
    }
    headers = {"Authorization": f"Bearer {settings.llm_api_key}", "Content-Type": "application/json"}
    last = ""
    async with httpx.AsyncClient(timeout=60) as client:
        for attempt in range(3):
            try:
                r = await client.post(url, json=payload, headers=headers)
            except httpx.HTTPError as e:
                last = f"network error: {e}"
            else:
                if r.status_code == 200:
                    return r.json()
                last = f"{r.status_code}: {r.text[:300]}"
                if r.status_code not in (429, 500, 502, 503, 504):
                    break
            await asyncio.sleep(1.5 * (attempt + 1))
    raise LLMError(f"The language model request failed ({last}).")
