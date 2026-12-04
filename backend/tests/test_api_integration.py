"""Integration tests against the seeded database.

These assume scripts/seed.py has already been run (M2), so counts are checked
loosely (>=0 / shape) rather than against exact numbers, since re-seeding with
different demo data is expected to change totals.
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.config import get_settings
from app.db.session import get_engine
from app.main import app
from app.models.product import Product

settings = get_settings()
client = TestClient(app)


def _has_seeded_data() -> bool:
    if not settings.database_url:
        return False
    engine = get_engine()
    if engine is None:
        return False
    try:
        from sqlalchemy.orm import Session

        with Session(engine) as session:
            return session.scalar(select(Product)) is not None
    except Exception:
        return False


pytestmark = pytest.mark.skipif(
    not _has_seeded_data(), reason="DATABASE_URL not set or database not seeded (run scripts/seed.py)"
)


def test_list_products():
    r = client.get("/api/products")
    assert r.status_code == 200
    products = r.json()
    assert len(products) >= 1
    assert products[0]["slug"] == settings.default_product_slug


def test_get_product_detail_by_slug():
    r = client.get(f"/api/products/{settings.default_product_slug}")
    assert r.status_code == 200
    body = r.json()
    assert body["review_count"] > 0
    assert "sentiment_breakdown" in body


def test_get_product_not_found():
    r = client.get("/api/products/does-not-exist")
    assert r.status_code == 404


def test_list_reviews_paginated():
    r = client.get("/api/reviews", params={"page": 1, "page_size": 10})
    assert r.status_code == 200
    body = r.json()
    assert len(body["items"]) <= 10
    assert body["meta"]["total"] > 0


def test_list_reviews_filter_by_sentiment():
    r = client.get("/api/reviews", params={"sentiment": "negative", "page_size": 5})
    assert r.status_code == 200
    for item in r.json()["items"]:
        assert item["sentiment"] == "negative"


def test_list_themes():
    r = client.get("/api/themes")
    assert r.status_code == 200
    assert len(r.json()) >= 1


def test_list_problems_sorted_by_evidence_strength():
    r = client.get("/api/problems", params={"page_size": 50})
    assert r.status_code == 200
    items = r.json()["items"]
    scores = [i["evidence_strength"] for i in items]
    assert scores == sorted(scores, reverse=True)


def test_list_events():
    r = client.get("/api/events")
    assert r.status_code == 200
    assert r.json()["meta"]["total"] >= 1


def test_analytics_overview():
    r = client.get("/api/analytics/overview")
    assert r.status_code == 200
    body = r.json()
    assert body["total_feedback"] > 0
    assert "sentiment_breakdown" in body


def test_analytics_trends():
    r = client.get("/api/analytics/trends", params={"days": 180})
    assert r.status_code == 200
    assert "points" in r.json()


def test_analytics_sources():
    r = client.get("/api/analytics/sources")
    assert r.status_code == 200
    assert len(r.json()["sources"]) >= 1


def test_analytics_problems():
    r = client.get("/api/analytics/problems")
    assert r.status_code == 200
    assert "problems" in r.json()


def test_search_sql_mode_no_query():
    r = client.get("/api/search", params={"page_size": 5})
    assert r.status_code == 200
    assert r.json()["mode"] == "sql"


def test_search_hybrid_mode_with_query():
    r = client.get("/api/search", params={"q": "slow performance", "page_size": 5})
    assert r.status_code == 200
    body = r.json()
    assert body["mode"] in ("hybrid", "keyword")
    assert body["query"] == "slow performance"


def test_ingestion_run_unknown_source_does_not_crash():
    r = client.post("/api/ingestion/run", json={"source": "not_a_real_source"})
    assert r.status_code == 200
    assert r.json()["status"] == "disabled"


def test_ingestion_run_youtube_without_credentials(monkeypatch):
    from types import SimpleNamespace

    # Ignore the real .env so the test passes whether or not a YouTube key is configured.
    monkeypatch.setattr(
        "app.api.ingestion.get_settings",
        lambda: SimpleNamespace(
            youtube_api_key=None, reddit_client_id=None, reddit_client_secret=None
        ),
    )
    r = client.post("/api/ingestion/run", json={"source": "youtube"})
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "disabled"
    assert "YOUTUBE_API_KEY" in body["configuration_required"]


def test_copilot_chat_returns_structured_response():
    r = client.post("/api/copilot/chat", json={"message": "What are the biggest complaints?"})
    assert r.status_code == 200
    body = r.json()
    assert "answer" in body and "limitations" in body and "tools_used" in body
    assert "Milestone 5" not in body["answer"]