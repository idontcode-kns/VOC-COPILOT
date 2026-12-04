from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_live_endpoint():
    r = client.get("/health/live")
    assert r.status_code == 200
    assert r.json() == {"status": "alive"}


def test_root_endpoint():
    r = client.get("/")
    assert r.status_code == 200
    assert r.json()["health"] == "/health"


def test_health_without_database(monkeypatch):
    """Missing DATABASE_URL must not crash the app: 200 + degraded."""
    monkeypatch.setattr("app.api.health.get_engine", lambda: None)
    r = client.get("/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "degraded"
    assert body["database"]["configured"] is False
    assert body["database"]["connected"] is False
    assert body["database"]["tables_expected"] == 12
    assert "X-Request-ID" in r.headers


def test_request_id_is_echoed():
    r = client.get("/health/live", headers={"X-Request-ID": "abc-123"})
    assert r.headers["X-Request-ID"] == "abc-123"