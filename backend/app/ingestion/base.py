"""Source adapter interface, shared record type, and a retrying HTTP helper."""

import time
from abc import ABC, abstractmethod
from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

import httpx

from app.utils.logging import get_logger

logger = get_logger("app.ingestion")

_RETRY_STATUS = {429, 500, 502, 503, 504}


class ConnectorError(Exception):
    """Connector-level failure (credentials, quota, network). Messages never contain secrets."""


@dataclass
class RawRecord:
    """One piece of feedback as an adapter sees it, before normalization."""

    source_id: str
    text: str
    source: str | None = None
    source_url: str | None = None
    title: str | None = None
    rating: float | None = None
    author: str | None = None
    published_at: datetime | str | None = None
    language: str | None = None
    version: str | None = None
    country: str | None = None
    platform: str | None = None
    helpful_count: int = 0
    # Optional pre-existing labels (used by the local importer; real sources leave these empty)
    sentiment: str | None = None
    sentiment_score: float | None = None
    theme: str | None = None
    problem: str | None = None
    severity: str | None = None
    is_demo: bool = False
    extra: dict[str, Any] = field(default_factory=dict)


@dataclass
class ConnectorStatus:
    status: str  # "ready" | "disabled"
    message: str
    configuration_required: list[str] = field(default_factory=list)


class SourceAdapter(ABC):
    name: str
    display_name: str
    support_level: str
    description: str = ""

    def missing_config(self) -> list[str]:
        """Names of env vars / settings that must be supplied. Empty means ready."""
        return []

    def check(self) -> ConnectorStatus:
        missing = self.missing_config()
        if missing:
            return ConnectorStatus(
                "disabled", f"{self.display_name} is not configured: {', '.join(missing)}", missing
            )
        return ConnectorStatus("ready", f"{self.display_name} is ready")

    @abstractmethod
    def fetch(self, limit: int) -> Iterator[RawRecord]:
        """Yield up to `limit` records. Raise ConnectorError on a source-level failure."""


def http_request(method: str, url: str, *, retries: int = 2, **kwargs: Any) -> httpx.Response:
    """HTTP call with timeout and bounded retries. Error text never includes the URL or params,
    because those can contain API keys."""
    last_exc: Exception | None = None
    for attempt in range(retries + 1):
        try:
            response = httpx.request(method, url, timeout=20.0, **kwargs)
            if response.status_code in _RETRY_STATUS and attempt < retries:
                time.sleep(1.5 * (attempt + 1))
                continue
            return response
        except httpx.HTTPError as exc:
            last_exc = exc
            if attempt < retries:
                time.sleep(1.5 * (attempt + 1))
    raise ConnectorError(f"Network request failed ({type(last_exc).__name__})")