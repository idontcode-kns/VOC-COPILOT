"""Endpoints added for the frontend. Require a seeded database (skipped otherwise)."""

import pytest


def test_sources_registry_reports_connector_status(client, db):
    r = client.get("/api/sources")
    assert r.status_code == 200
    items = r.json()
    assert any(s["name"] == "local_import" for s in items)
    for s in items:
        assert s["status"] in {"ready", "disabled", "unknown"}
        assert isinstance(s["configuration_required"], list)


def test_unknown_source_detail_is_404(client, db):
    assert client.get("/api/sources/not-a-source/detail").status_code == 404


def test_source_detail_shape(client, db):
    r = client.get("/api/sources/local_import/detail", params={"days": 540})
    assert r.status_code == 200
    body = r.json()
    assert {"source", "days", "total", "themes", "problems", "trend"} <= set(body)


def test_filter_options_shape(client, db):
    r = client.get("/api/filters")
    assert r.status_code == 200
    body = r.json()
    for key in ("sources", "themes", "problems", "languages", "versions", "platforms", "countries"):
        assert isinstance(body[key], list)


def test_event_comparison_never_claims_causality(client, db):
    events = client.get("/api/events", params={"page_size": 1}).json()["items"]
    if not events:
        pytest.skip("no product events seeded")
    r = client.get(f"/api/events/{events[0]['id']}/comparison", params={"window_days": 14})
    assert r.status_code == 200
    body = r.json()
    assert body["before"]["days"] == 14
    assert "does not establish cause" in body["statement"]
    assert "caused" not in body["statement"].lower()


def test_event_comparison_unknown_event_is_404(client, db):
    r = client.get("/api/events/00000000-0000-0000-0000-000000000000/comparison")
    assert r.status_code == 404


def test_problem_explore_breakdown(client, db):
    problems = client.get("/api/problems", params={"page_size": 1}).json()["items"]
    if not problems:
        pytest.skip("no problems seeded")
    r = client.get(f"/api/explore/problem/{problems[0]['id']}")
    assert r.status_code == 200
    body = r.json()
    assert body["total"] >= 0
    assert isinstance(body["weekly"], list)
    assert body["demo_count"] <= body["total"]


def test_theme_explore_breakdown(client, db):
    themes = [t for t in client.get("/api/themes").json() if t["review_count"] > 0]
    if not themes:
        pytest.skip("no themes with reviews")
    r = client.get(f"/api/explore/theme/{themes[0]['id']}")
    assert r.status_code == 200
    assert set(r.json()["source_breakdown"]) <= {s["name"] for s in client.get("/api/sources").json()}


def test_health_exposes_metrics_and_ingestion_runs(client, db):
    body = client.get("/health").json()
    assert {"requests", "ai"} <= set(body["metrics"])
    assert {"calls", "failures", "invalid_json"} <= set(body["metrics"]["ai"])
    assert isinstance(body["ingestion"]["recent_runs"], list)
    assert "semantic_search_enabled" in body["features"]