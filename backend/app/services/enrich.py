"""Rule-based sentiment, theme, and severity. Free, deterministic, no LLM.

These are heuristics. Confidence values are heuristic scores, not calibrated probabilities,
and rows classified here are tagged metadata.classified_by = "rules".
"""

import re
from dataclasses import dataclass

POSITIVE = {
    "great", "love", "loved", "excellent", "amazing", "helpful", "fast", "impressed", "useful",
    "best", "awesome", "good", "fantastic", "smooth", "reliable", "accurate", "intuitive",
    "perfect", "improved", "better", "essential", "happy", "works", "wonderful", "saves",
}
NEGATIVE = {
    "bad", "slow", "terrible", "awful", "worst", "useless", "broken", "crash", "crashes",
    "crashing", "crashed", "frustrating", "annoying", "hate", "wrong", "bug", "bugs", "buggy",
    "fails", "failed", "failing", "unusable", "confusing", "disappointing", "disappointed",
    "laggy", "stuck", "charged", "excessive", "forgets", "stopped", "problem", "issue", "error",
}
NEGATIONS = {"not", "no", "never", "isn't", "doesn't", "don't", "didn't", "won't", "cannot", "can't"}

THEME_KEYWORDS: dict[str, list[str]] = {
    "performance": ["slow", "lag", "latency", "sluggish", "takes forever", "peak hours", "delay"],
    "reliability": ["crash", "disconnect", "outage", "unstable", "keeps failing", "freez", "error"],
    "ux": ["sidebar", "confusing", "navigation", "interface", "layout", "dark mode", "contrast", "cluttered", "redesign"],
    "authentication": ["login", "log in", "sign in", "signin", "password", "redirect loop", "sso", "2fa", "authenticat"],
    "pricing": ["price", "pricing", "charged", "subscription", "billing", "trial", "refund", "expensive"],
    "accuracy": ["wrong", "incorrect", "inaccura", "hallucinat", "mistake", "misrecogni"],
    "ai-quality": ["citation", "answer quality", "nonsense", "generic answer"],
    "integrations": ["integration", "plugin", "plug-in", "connector", "zapier"],
    "office-integration": ["outlook", "excel", "powerpoint", "onenote", "office 365", "microsoft 365", "m365"],
    "mobile-experience": ["android", "ios", "iphone", "mobile app", "tablet"],
    "desktop-experience": ["desktop app", "windows app", "memory usage", "taskbar", "mac app"],
    "developer-experience": ["vs code", "vscode", "code completion", "terminal", "jetbrains", "github copilot"],
    "privacy": ["privacy", "training data", "data collection", "tracking", "telemetry", "gdpr"],
    "enterprise-controls": ["admin", "tenant", "permission", "compliance", "governance", "enterprise"],
    "usage-limits": ["usage limit", "quota", "daily cap", "rate limit", "message cap", "throttl", "limit"],
    "notifications": ["notification", "popup", "pop-up", "spam"],
    "search": ["search", "bing"],
    "context-retention": ["forgets", "forgot", "earlier in the conversation", "long conversation", "lose context", "context"],
}
_THEME_PATTERNS = {
    slug: re.compile("|".join(r"\b" + re.escape(k) for k in kws), re.IGNORECASE)
    for slug, kws in THEME_KEYWORDS.items()
}

CRITICAL_PHRASES = [
    "data loss", "lost my data", "security", "breach", "leak", "can't log in",
    "cannot log in", "unable to log in", "locked out",
]
HIGH_PHRASES = [
    "crash", "unusable", "broken", "charged", "stuck", "won't", "fails", "failing",
    "not working", "doesn't work", "does not work", "forgets",
]


@dataclass
class Classification:
    sentiment: str
    score: float
    theme: str | None
    severity: str | None
    confidence: float


def classify_sentiment(text: str, rating: int | float | None) -> tuple[str, float, int, int]:
    tokens = re.findall(r"[a-z']+", text.lower())
    pos = neg = 0
    for i, token in enumerate(tokens):
        polarity = 1 if token in POSITIVE else -1 if token in NEGATIVE else 0
        if polarity and i > 0 and tokens[i - 1] in NEGATIONS:
            polarity = -polarity
        if polarity > 0:
            pos += 1
        elif polarity < 0:
            neg += 1

    lexicon = (pos - neg) / (pos + neg) if pos + neg else 0.0
    if rating:
        score = 0.6 * ((float(rating) - 3.0) / 2.0) + 0.4 * lexicon
    else:
        score = lexicon

    if pos >= 1 and neg >= 1 and abs(score) < 0.35:
        sentiment = "mixed"
    elif score >= 0.2:
        sentiment = "positive"
    elif score <= -0.2:
        sentiment = "negative"
    else:
        sentiment = "neutral"
    return sentiment, round(max(-1.0, min(1.0, score)), 3), pos, neg


def classify_theme(text: str) -> str | None:
    best_slug, best_hits = None, 0
    for slug, pattern in _THEME_PATTERNS.items():
        hits = len(pattern.findall(text))
        if hits > best_hits:
            best_slug, best_hits = slug, hits
    return best_slug


def classify_severity(text: str, sentiment: str, score: float) -> str | None:
    if sentiment != "negative":
        return None
    lowered = text.lower()
    if any(p in lowered for p in CRITICAL_PHRASES):
        return "critical"
    if any(p in lowered for p in HIGH_PHRASES):
        return "high"
    return "medium" if score <= -0.5 else "low"


def classify(text: str, rating: int | float | None = None) -> Classification:
    sentiment, score, _pos, _neg = classify_sentiment(text, rating)
    theme = classify_theme(text)
    severity = classify_severity(text, sentiment, score)
    confidence = round(min(0.85, 0.35 + 0.5 * abs(score)), 3)
    return Classification(sentiment, score, theme, severity, confidence)