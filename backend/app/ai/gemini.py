"""Minimal Gemini client over the public REST API (free-tier friendly, no SDK needed).

Every failure mode (no key, quota, network, unusable output) is raised as GeminiUnavailable,
so callers can fall back instead of crashing. The API key is sent in a header and never logged.
"""

import json
import re
from typing import TypeVar

from pydantic import BaseModel, ValidationError

from app.config import get_settings
from app.ingestion.base import ConnectorError, http_request
from app.utils.logging import get_logger, log_event

logger = get_logger("app.ai.gemini")
T = TypeVar("T", bound=BaseModel)

API_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
AI_METRICS = {"calls": 0, "failures": 0, "invalid_json": 0}
_FENCE_RE = re.compile(r"^```(?:json)?\s*|\s*```$", re.IGNORECASE)


class GeminiUnavailable(Exception):
    """Gemini cannot be used right now (no key, quota, network error, or unusable output)."""


def gemini_available() -> bool:
    return bool(get_settings().gemini_api_key)


def _strip_fences(text: str) -> str:
    return _FENCE_RE.sub("", text.strip()).strip()


def _call(prompt: str, system: str) -> str:
    settings = get_settings()
    if not settings.gemini_api_key:
        raise GeminiUnavailable("GEMINI_API_KEY is not configured")
    body = {
        "systemInstruction": {"parts": [{"text": system}]},
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.2, "responseMimeType": "application/json"},
    }
    try:
        response = http_request(
            "POST",
            API_URL.format(model=settings.gemini_model),
            headers={"x-goog-api-key": settings.gemini_api_key, "Content-Type": "application/json"},
            json=body,
        )
    except ConnectorError as exc:
        raise GeminiUnavailable(str(exc)) from exc
    if response.status_code != 200:
        raise GeminiUnavailable(f"Gemini returned HTTP {response.status_code}")
    try:
        return response.json()["candidates"][0]["content"]["parts"][0]["text"]
    except (KeyError, IndexError, TypeError, ValueError) as exc:
        raise GeminiUnavailable("Gemini returned an unexpected response shape") from exc


def generate_structured(prompt: str, system: str, model_cls: type[T], retries: int = 1) -> T:
    """Ask Gemini for JSON and validate it with Pydantic. Retries once on invalid output."""
    attempt_prompt = prompt
    last_error = "unknown"
    for attempt in range(retries + 1):
        AI_METRICS["calls"] += 1
        try:
            raw = _call(attempt_prompt, system)
        except GeminiUnavailable:
            AI_METRICS["failures"] += 1
            raise
        try:
            return model_cls.model_validate(json.loads(_strip_fences(raw)))
        except (ValueError, ValidationError) as exc:
            AI_METRICS["invalid_json"] += 1
            last_error = type(exc).__name__
            log_event(logger, "gemini_invalid_response", attempt=attempt + 1, error_type=last_error)
            attempt_prompt = (
                prompt
                + "\n\nYour previous reply was not valid JSON for the required schema. "
                "Reply with ONLY the JSON object."
            )
    AI_METRICS["failures"] += 1
    raise GeminiUnavailable(f"Gemini returned unusable output ({last_error})")