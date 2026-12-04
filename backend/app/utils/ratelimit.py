"""In-process sliding-window rate limiter. No Redis needed.

Limits are per process: if the API runs several instances, each keeps its own counters, and a
restart resets them. That is fine for a free single-instance MVP; production-scale limiting
would need a shared store (for example Redis or the hosting platform's edge limiter).
"""

import threading
import time
from collections import deque

from fastapi import Request


def client_ip(request: Request) -> str:
    """Best-effort client address. X-Forwarded-For can be spoofed, so treat limits as approximate."""
    forwarded = request.headers.get("x-forwarded-for", "")
    if forwarded:
        first = forwarded.split(",")[0].strip()
        if first:
            return first[:64]
    return request.client.host if request.client else "unknown"


class SlidingWindowLimiter:
    def __init__(self, max_keys: int = 10_000) -> None:
        self._hits: dict[str, deque[float]] = {}
        self._lock = threading.Lock()
        self._max_keys = max_keys

    def check(
        self, key: str, limit: int, window: float = 60.0, now: float | None = None
    ) -> tuple[bool, int]:
        """Record a hit. Returns (allowed, retry_after_seconds). A limit of 0 disables checking."""
        if limit <= 0:
            return True, 0
        current = time.monotonic() if now is None else now
        cutoff = current - window
        with self._lock:
            hits = self._hits.get(key)
            if hits is None:
                if len(self._hits) >= self._max_keys:
                    self._prune(cutoff)
                hits = self._hits[key] = deque()
            while hits and hits[0] <= cutoff:
                hits.popleft()
            if len(hits) >= limit:
                return False, max(1, int(hits[0] + window - current) + 1)
            hits.append(current)
            return True, 0

    def _prune(self, cutoff: float) -> None:
        expired = [k for k, hits in self._hits.items() if not hits or hits[-1] <= cutoff]
        for key in expired:
            del self._hits[key]
        if len(self._hits) >= self._max_keys:
            self._hits.clear()  # memory guard: fail open rather than grow without bound