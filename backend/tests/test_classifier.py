import json
from types import SimpleNamespace

import pytest
from pydantic import ValidationError

from app.ai import classifier, gemini
from app.ai.classifier import LLMClassification, classify_review

GOOD = {
    "sentiment": "negative",
    "sentiment_score": -0.7,
    "theme": "Context Retention",
    "problem": "Forgets earlier instructions",
    "severity": "high",
    "feature": "chat",
    "intent": "complaint",
    "confidence": 0.8,
}


def test_valid_payload_slugifies_theme():
    assert LLMClassification(**GOOD).theme == "context-retention"


def test_rejects_unknown_severity():
    with pytest.raises(ValidationError):
        LLMClassification(**{**GOOD, "severity": "catastrophic"})


def test_rejects_out_of_range_score():
    with pytest.raises(ValidationError):
        LLMClassification(**{**GOOD, "sentiment_score": 1.5})


def test_fenced_json_from_gemini_is_accepted(monkeypatch):
    monkeypatch.setattr(classifier, "gemini_available", lambda: True)
    monkeypatch.setattr(
        gemini, "_call", lambda prompt, system: "```json\n" + json.dumps(GOOD) + "\n```"
    )
    result = classify_review("It forgets what I said earlier", 2)
    assert result.source == "gemini"
    assert result.data.theme == "context-retention"


def test_malformed_llm_response_retries_once_then_falls_back(monkeypatch):
    calls = []

    def bad_call(prompt, system):
        calls.append(1)
        return "this is not json"

    monkeypatch.setattr(classifier, "gemini_available", lambda: True)
    monkeypatch.setattr(gemini, "_call", bad_call)
    result = classify_review("This app keeps crashing", 1)
    assert len(calls) == 2  # first try + exactly one retry
    assert result.source == "rules"
    assert result.data.sentiment == "negative"


def test_missing_api_key_raises_unavailable(monkeypatch):
    monkeypatch.setattr(
        gemini, "get_settings", lambda: SimpleNamespace(gemini_api_key=None, gemini_model="m")
    )
    with pytest.raises(gemini.GeminiUnavailable):
        gemini.generate_structured("p", "s", LLMClassification)


def test_no_gemini_uses_rules(monkeypatch):
    monkeypatch.setattr(classifier, "gemini_available", lambda: False)
    result = classify_review("Love it, great and helpful", 5)
    assert result.source == "rules"
    assert result.data.sentiment == "positive"