"""Local CSV/JSON importer. Works with no network and no API keys."""

import csv
import hashlib
import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from app.config import REPO_ROOT
from app.ingestion.base import ConnectorError, RawRecord, SourceAdapter

DEFAULT_PATH = REPO_ROOT / "data" / "demo_reviews.csv"


def _clean(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _to_float(value: Any) -> float | None:
    try:
        return float(value) if _clean(value) is not None else None
    except (TypeError, ValueError):
        return None


def _to_int(value: Any, default: int = 0) -> int:
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return default


def _truthy(value: Any) -> bool:
    return str(value).strip().lower() in {"1", "true", "yes", "y"}


def row_to_record(row: dict[str, Any]) -> RawRecord:
    text = _clean(row.get("text") or row.get("review") or row.get("content")) or ""
    source = _clean(row.get("source"))
    source_id = _clean(row.get("source_id") or row.get("id"))
    if not source_id:
        digest = hashlib.sha1(f"{source}|{text}".encode()).hexdigest()[:16]
        source_id = f"local-{digest}"
    return RawRecord(
        source_id=source_id,
        text=text,
        source=source,
        source_url=_clean(row.get("source_url") or row.get("url")),
        title=_clean(row.get("title")),
        rating=_to_float(row.get("rating")),
        author=_clean(row.get("author")),
        published_at=_clean(row.get("published_at") or row.get("date")),
        language=_clean(row.get("language")),
        version=_clean(row.get("version")),
        country=_clean(row.get("country")),
        platform=_clean(row.get("platform")),
        helpful_count=_to_int(row.get("helpful_count")),
        sentiment=_clean(row.get("sentiment")),
        sentiment_score=_to_float(row.get("sentiment_score")),
        theme=_clean(row.get("theme")),
        problem=_clean(row.get("problem")),
        severity=_clean(row.get("severity")),
        is_demo=_truthy(row.get("is_demo")),
    )


class LocalAdapter(SourceAdapter):
    name = "local_import"
    display_name = "Local CSV/JSON"
    support_level = "DEMO_ONLY"
    description = "Local file ingestion. Used for the demo dataset and manual imports."

    def __init__(self, path: str | None = None) -> None:
        self.path = Path(path).expanduser() if path else DEFAULT_PATH

    def missing_config(self) -> list[str]:
        return [] if self.path.exists() else [f"file not found: {self.path}"]

    def fetch(self, limit: int) -> Iterator[RawRecord]:
        if not self.path.exists():
            raise ConnectorError(f"File not found: {self.path}")
        try:
            if self.path.suffix.lower() == ".json":
                data = json.loads(self.path.read_text(encoding="utf-8"))
                rows = data.get("reviews", []) if isinstance(data, dict) else data
            else:
                with self.path.open(encoding="utf-8", newline="") as handle:
                    rows = list(csv.DictReader(handle))
        except (OSError, ValueError, csv.Error) as exc:
            raise ConnectorError(f"Could not read {self.path.name}: {type(exc).__name__}") from exc
        for row in rows[:limit]:
            if isinstance(row, dict):
                yield row_to_record(row)