from types import SimpleNamespace

import pytest
from sqlalchemy import select

from app.config import get_settings
from app.models.product import Product
from app.services import search as search_service


def _product_id(db):
    return db.scalar(select(Product.id).where(Product.slug == get_settings().default_product_slug))


def test_keyword_search_stays_inside_the_product(db):
    pid = _product_id(db)
    rows, mode = search_service.search_reviews(db, pid, "slow", mode="keyword", limit=5)
    assert mode == "keyword"
    assert all(r.product_id == pid for r in rows)


def test_semantic_failure_degrades_to_keyword(db, monkeypatch):
    def boom(*args, **kwargs):
        raise RuntimeError("embedding model unavailable")

    monkeypatch.setattr(search_service, "_semantic", boom)
    rows, mode = search_service.search_reviews(db, _product_id(db), "slow", mode="hybrid", limit=5)
    assert mode == "keyword"
    assert isinstance(rows, list)


def test_disabled_semantic_search_never_calls_the_embedder(db, monkeypatch):
    def must_not_run(*args, **kwargs):
        raise AssertionError("semantic search ran although it is disabled")

    monkeypatch.setattr(search_service, "_semantic", must_not_run)
    monkeypatch.setattr(
        search_service, "get_settings", lambda: SimpleNamespace(semantic_search_enabled=False)
    )
    _, mode = search_service.search_reviews(db, _product_id(db), "slow", mode="hybrid", limit=5)
    assert mode == "keyword"


@pytest.mark.slow
def test_vector_search_returns_results_for_a_related_query(db):
    rows, mode = search_service.search_reviews(
        db, _product_id(db), "answers take a long time to appear", mode="semantic", limit=5
    )
    assert mode == "semantic"
    assert len(rows) > 0