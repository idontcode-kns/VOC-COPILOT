from fastapi.testclient import TestClient

from app.config import get_settings
from app.main import create_app
from app.utils.ratelimit import SlidingWindowLimiter


def test_allows_up_to_limit_then_blocks():
    limiter = SlidingWindowLimiter()
    for i in range(3):
        assert limiter.check("a", 3, 60, now=100.0 + i)[0]
    allowed, retry = limiter.check("a", 3, 60, now=103.0)
    assert allowed is False
    assert retry >= 1


def test_window_expires():
    limiter = SlidingWindowLimiter()
    for i in range(3):
        limiter.check("a", 3, 60, now=float(i))
    assert limiter.check("a", 3, 60, now=61.0)[0] is True


def test_keys_are_independent():
    limiter = SlidingWindowLimiter()
    limiter.check("a", 1, 60, now=0.0)
    assert limiter.check("a", 1, 60, now=1.0)[0] is False
    assert limiter.check("b", 1, 60, now=1.0)[0] is True


def test_zero_limit_disables_checking():
    limiter = SlidingWindowLimiter()
    assert all(limiter.check("a", 0, 60, now=float(i))[0] for i in range(50))


def test_http_429_after_limit(monkeypatch):
    monkeypatch.setenv("RATE_LIMIT_PER_MINUTE", "3")
    get_settings.cache_clear()
    try:
        client = TestClient(create_app())
        responses = [client.get("/api/products") for _ in range(5)]
    finally:
        monkeypatch.undo()
        get_settings.cache_clear()
    assert all(r.status_code != 429 for r in responses[:3])
    assert [r.status_code for r in responses[3:]] == [429, 429]
    assert "Retry-After" in responses[3].headers
    assert "X-Request-ID" in responses[3].headers


def test_limits_are_per_client_address(monkeypatch):
    monkeypatch.setenv("RATE_LIMIT_PER_MINUTE", "2")
    get_settings.cache_clear()
    try:
        client = TestClient(create_app())
        a = [client.get("/api/products", headers={"x-forwarded-for": "10.0.0.1"}).status_code for _ in range(3)]
        b = client.get("/api/products", headers={"x-forwarded-for": "10.0.0.2"}).status_code
    finally:
        monkeypatch.undo()
        get_settings.cache_clear()
    assert a[2] == 429
    assert b != 429


def test_health_is_never_rate_limited(monkeypatch):
    monkeypatch.setenv("RATE_LIMIT_PER_MINUTE", "1")
    get_settings.cache_clear()
    try:
        client = TestClient(create_app())
        codes = [client.get("/health/live").status_code for _ in range(5)]
    finally:
        monkeypatch.undo()
        get_settings.cache_clear()
    assert codes == [200] * 5


def test_oversized_body_is_rejected(client):
    r = client.post(
        "/api/copilot/chat",
        content="x" * 70_000,
        headers={"content-type": "application/json"},
    )
    assert r.status_code == 413