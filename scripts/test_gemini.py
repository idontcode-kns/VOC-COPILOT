"""Check that the Gemini key and model work. Never prints the key.

If the call fails, it also lists the Flash models your key can call, so you can set
GEMINI_MODEL in .env to one that exists.

Usage (repo root, venv active):
    python scripts\\test_gemini.py
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from pydantic import BaseModel  # noqa: E402

from app.ai.gemini import GeminiUnavailable, gemini_available, generate_structured  # noqa: E402
from app.config import get_settings  # noqa: E402
from app.ingestion.base import ConnectorError, http_request  # noqa: E402


class Ping(BaseModel):
    ok: bool


def list_models(key: str) -> list[str]:
    try:
        response = http_request(
            "GET",
            "https://generativelanguage.googleapis.com/v1beta/models",
            headers={"x-goog-api-key": key},
            params={"pageSize": 200},
        )
    except ConnectorError:
        return []
    if response.status_code != 200:
        return []
    names = []
    for model in response.json().get("models", []):
        if "generateContent" in model.get("supportedGenerationMethods", []):
            names.append(str(model.get("name", "")).removeprefix("models/"))
    return sorted(n for n in names if "flash" in n)


def main() -> int:
    settings = get_settings()
    if not gemini_available():
        print("WARNING: GEMINI_API_KEY is not set. The app works without it: the copilot returns")
        print("         a direct database readout instead of an AI summary.")
        return 0
    try:
        result = generate_structured(
            'Reply with exactly this JSON: {"ok": true}', "You output JSON only.", Ping
        )
    except GeminiUnavailable as exc:
        print(f"FAIL: Gemini call failed ({exc}). Model in use: {settings.gemini_model}")
        models = list_models(settings.gemini_api_key or "")
        if models:
            print("Flash models your key can call (put one in GEMINI_MODEL in .env):")
            for name in models:
                print(f"  {name}")
        else:
            print("Could not list models. Check the key in Google AI Studio.")
        print("Free-tier quotas can be 0 for some models; try a different model from the list.")
        return 1
    print(f"PASS: Gemini responded (model {settings.gemini_model}, ok={result.ok})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())