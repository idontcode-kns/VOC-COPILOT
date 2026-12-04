"""Tiny in-process request counters, exposed through /health. They reset on restart."""

_STATE: dict[str, float] = {
    "total": 0,
    "errors_5xx": 0,
    "rate_limited": 0,
    "latency_ms_total": 0.0,
}


def record_request(status: int, duration_ms: float) -> None:
    _STATE["total"] += 1
    _STATE["latency_ms_total"] += duration_ms
    if status >= 500:
        _STATE["errors_5xx"] += 1
    if status == 429:
        _STATE["rate_limited"] += 1


def snapshot() -> dict[str, float | int]:
    total = int(_STATE["total"])
    return {
        "total": total,
        "errors_5xx": int(_STATE["errors_5xx"]),
        "rate_limited": int(_STATE["rate_limited"]),
        "avg_latency_ms": round(_STATE["latency_ms_total"] / total, 1) if total else 0.0,
    }