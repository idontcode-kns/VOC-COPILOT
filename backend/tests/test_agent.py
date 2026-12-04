import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agents import graph as agent_graph
from app.agents.graph import fallback_findings, has_evidence, route_question, strip_urls
from app.agents.tools import TOOLS, run_tool
from app.config import get_settings
from app.db.session import get_engine
from app.models.product import Product


def _names(plan):
    return [c["name"] for c in plan]


def test_router_parses_days_sentiment_and_theme():
    plan = route_question("Show negative feedback about performance from the last 30 days")
    search = next(c for c in plan if c["name"] == "search_reviews")
    assert search["args"]["sentiment"] == "negative"
    assert search["args"]["days"] == 30
    assert search["args"]["theme"] == "performance"


def test_router_source_and_event_questions():
    assert "get_source_breakdown" in _names(route_question("Compare Copilot feedback across sources"))
    assert "get_recent_changes" in _names(route_question("What changed after the latest product event?"))


def test_router_never_exceeds_four_calls_and_always_searches():
    plan = route_question("compare sources after the release, show evidence and trend for performance")
    assert len(plan) <= 4
    assert "search_reviews" in _names(plan)


def test_all_eight_tools_registered():
    assert set(TOOLS) == {
        "search_reviews", "get_product_metrics", "get_theme_trend", "get_problem_evidence",
        "compare_products", "get_source_breakdown", "get_recent_changes", "get_review_by_id",
    }


def test_unknown_tool_returns_error_not_exception():
    out = run_tool(None, "does_not_exist", {})
    assert out["error"].startswith("unknown_tool")
    assert out["evidence_count"] == 0


def test_urls_are_stripped_from_model_text():
    assert "http" not in strip_urls("See https://evil.example/fake for details")


def test_empty_results_mean_no_evidence():
    results = [{"tool": "get_product_metrics", "args": {}, "output": {"total_reviews": 0, "evidence_count": 0}}]
    assert has_evidence(results) is False
    assert fallback_findings(results) == []


def test_fallback_findings_reports_tool_numbers():
    results = [
        {
            "tool": "search_reviews",
            "args": {},
            "output": {"count": 3, "mode": "keyword", "review_ids": [], "evidence_count": 3},
        }
    ]
    assert has_evidence(results) is True
    assert "3 relevant reviews" in fallback_findings(results)[0]


def _seeded() -> bool:
    if not get_settings().database_url:
        return False
    try:
        engine = get_engine()
        with Session(engine) as s:
            return s.scalar(select(Product)) is not None
    except Exception:
        return False


needs_db = pytest.mark.skipif(not _seeded(), reason="database not configured or not seeded")


@pytest.fixture
def session():
    with Session(get_engine()) as s:
        yield s


@needs_db
def test_metrics_tool_reads_database(session):
    out = run_tool(session, "get_product_metrics", {})
    assert out["total_reviews"] > 0
    assert "sentiment_breakdown" in out


@needs_db
def test_copilot_without_gemini_returns_readout(monkeypatch, session):
    monkeypatch.setattr(agent_graph, "gemini_available", lambda: False)
    out = agent_graph.run_copilot(session, "What are the biggest recent complaints?", None)
    assert out["ai_used"] is False
    assert out["key_findings"]
    assert any("direct database readout" in text for text in out["limitations"])
    for review in out["evidence"]:
        assert review.source_url is None or review.source_url.startswith("http")


@needs_db
def test_copilot_unknown_product_says_insufficient_evidence(monkeypatch, session):
    monkeypatch.setattr(agent_graph, "gemini_available", lambda: False)
    out = agent_graph.run_copilot(session, "Any complaints?", "no-such-product")
    assert out["insufficient_evidence"] is True
    assert out["evidence"] == []