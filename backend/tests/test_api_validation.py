"""Input validation. These run without a database (the DB dependency is overridden)."""

import uuid


def test_page_size_above_limit_rejected(client, no_db):
    assert client.get("/api/reviews", params={"page_size": 500}).status_code == 422


def test_page_zero_rejected(client, no_db):
    assert client.get("/api/reviews", params={"page": 0}).status_code == 422


def test_rating_out_of_range_rejected(client, no_db):
    assert client.get("/api/reviews", params={"rating": 9}).status_code == 422


def test_review_id_must_be_uuid(client, no_db):
    assert client.get("/api/reviews/not-a-uuid").status_code == 422


def test_search_empty_query_rejected(client, no_db):
    assert client.get("/api/search", params={"q": ""}).status_code == 422


def test_search_unknown_mode_rejected(client, no_db):
    assert client.get("/api/search", params={"q": "x", "mode": "bogus"}).status_code == 422


def test_copilot_empty_message_rejected(client, no_db):
    assert client.post("/api/copilot/chat", json={"message": ""}).status_code == 422


def test_copilot_message_too_long_rejected(client, no_db):
    assert client.post("/api/copilot/chat", json={"message": "x" * 1001}).status_code == 422


def test_ingestion_requires_source(client, no_db):
    assert client.post("/api/ingestion/run", json={}).status_code == 422


def test_event_comparison_window_bounds(client, no_db):
    url = f"/api/events/{uuid.uuid4()}/comparison"
    assert client.get(url, params={"window_days": 1}).status_code == 422


def test_explore_requires_uuid(client, no_db):
    assert client.get("/api/explore/theme/not-a-uuid").status_code == 422
    assert client.get("/api/explore/problem/not-a-uuid").status_code == 422