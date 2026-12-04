"""A product with no feedback must not crash analytics, search, or the copilot."""

import uuid
from types import SimpleNamespace

import pytest
from sqlalchemy import delete

from app.agents import graph as agent_graph
from app.models.product import Product


@pytest.fixture
def empty_product(db):
    slug = f"empty-test-{uuid.uuid4().hex[:8]}"
    db.add(Product(slug=slug, name="Empty Test", company="Test"))
    db.commit()
    yield slug
    db.rollback()
    db.execute(delete(Product).where(Product.slug == slug))
    db.commit()


def test_analytics_handle_zero_reviews(client, empty_product):
    overview = client.get("/api/analytics/overview", params={"product": empty_product})
    assert overview.status_code == 200
    body = overview.json()
    assert body["total_feedback"] == 0
    assert body["recent_feedback"] == []
    assert body["emerging_problems_count"] == 0

    assert client.get("/api/analytics/trends", params={"product": empty_product}).json()["points"] == []
    assert client.get("/api/analytics/sources", params={"product": empty_product}).json()["sources"] == []
    assert client.get("/api/analytics/themes", params={"product": empty_product}).json()["themes"] == []
    assert client.get("/api/analytics/problems", params={"product": empty_product}).json()["problems"] == []


def test_listing_and_search_handle_zero_reviews(client, empty_product):
    reviews = client.get("/api/reviews", params={"product": empty_product})
    assert reviews.status_code == 200
    assert reviews.json()["meta"]["total"] == 0

    search = client.get("/api/search", params={"q": "anything", "mode": "keyword", "product": empty_product})
    assert search.status_code == 200
    assert search.json()["items"] == []


def test_copilot_says_it_lacks_evidence(client, empty_product, monkeypatch):
    monkeypatch.setattr(agent_graph, "gemini_available", lambda: False)
    monkeypatch.setattr(
        "app.services.search.get_settings", lambda: SimpleNamespace(semantic_search_enabled=False)
    )
    r = client.post("/api/copilot/chat", json={"message": "What are the biggest complaints?", "product": empty_product})
    assert r.status_code == 200
    body = r.json()
    assert body["insufficient_evidence"] is True
    assert body["evidence"] == []
    assert body["answer"] == agent_graph.INSUFFICIENT