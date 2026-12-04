"""Deterministic, rule-based normalization. No LLM calls here."""

import hashlib
import re
import unicodedata

_WHITESPACE_RE = re.compile(r"\s+")

_SOURCE_ALIASES = {
    "google play": "google_play",
    "googleplay": "google_play",
    "play store": "google_play",
    "youtube": "youtube",
    "reddit": "reddit",
    "github": "github",
    "web": "web",
    "csv": "local_import",
    "local": "local_import",
}


def normalize_whitespace(text: str) -> str:
    if not text:
        return ""
    text = unicodedata.normalize("NFKC", text)
    return _WHITESPACE_RE.sub(" ", text).strip()


def normalize_source_name(raw: str) -> str:
    key = raw.strip().lower()
    return _SOURCE_ALIASES.get(key, key.replace(" ", "_"))


def normalize_rating(raw: str | float | int | None, scale_max: float = 5.0) -> int | None:
    """Clamp any numeric rating onto an integer 1-5 scale. Returns None for missing/invalid."""
    if raw is None or raw == "":
        return None
    try:
        value = float(raw)
    except (TypeError, ValueError):
        return None
    if scale_max and scale_max != 5.0:
        value = value / scale_max * 5.0
    value = max(1.0, min(5.0, value))
    return round(value)


def compute_review_hash(*, source: str, source_id: str, text: str) -> str:
    """Stable identity hash for exact-duplicate detection.

    Deliberately independent of the (product_id, source, source_id) DB unique
    constraint: the same underlying review re-posted under a different
    source_id (e.g. re-scraped) should still hash the same way.
    """
    normalized_text = normalize_whitespace(text).lower()
    normalized_text = re.sub(r"[^\w\s]", "", normalized_text)
    payload = f"{normalize_source_name(source)}|{normalized_text}"
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def is_valid_review_text(text: str | None, min_length: int = 3) -> bool:
    return bool(text) and len(normalize_whitespace(text)) >= min_length