"""Copilot tools. Every number the copilot reports comes from here (SQL), never from the LLM.

Each tool returns a plain dict. "evidence_count" says how much underlying data backed the result
(0 means "no evidence"), and "review_ids" lists real review rows the answer may cite.
"""

import inspect
import re
import uuid
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models.event import ProductEvent
from app.models.problem import Problem, ProblemReview
from app.models.product import Product
from app.models.review import Review
from app.services import search as search_service
from app.services.evidence import compute_growth_rate
from app.utils.logging import get_logger

logger = get_logger("app.copilot.tools")

SENTIMENTS = {"positive", "negative", "neutral", "mixed"}
SEVERITIES = {"low", "medium", "high", "critical"}
_NOT_FOUND = {"error": "product_not_found", "evidence_count": 0}


# ---------------------------------------------------------------- helpers
def _int(value: Any, default: int, lo: int, hi: int) -> int:
    try:
        number = int(value)
    except (TypeError, ValueError):
        return default
    return max(lo, min(hi, number))


def _slug(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")


def _iso(value: datetime | None) -> str | None:
    return value.isoformat() if value else None


def _get_product(session: Session, product: str | None) -> Product | None:
    slug = product or get_settings().default_product_slug
    found = None
    try:
        found = session.get(Product, uuid.UUID(str(slug)))
    except ValueError:
        pass
    return found or session.scalar(select(Product).where(Product.slug == str(slug)))


def _live(product_id: uuid.UUID) -> list:
    return [Review.product_id == product_id, Review.is_duplicate.is_(False)]


def _count(session: Session, conds: list) -> int:
    return session.scalar(select(func.count(Review.id)).where(*conds)) or 0


def _sentiment_counts(session: Session, conds: list) -> dict[str, int]:
    rows = session.execute(
        select(Review.sentiment, func.count(Review.id))
        .where(*conds, Review.sentiment.isnot(None))
        .group_by(Review.sentiment)
    ).all()
    return {s: c for s, c in rows}


def _avg_rating(session: Session, conds: list) -> float | None:
    value = session.scalar(select(func.avg(Review.rating)).where(*conds, Review.rating.isnot(None)))
    return round(float(value), 2) if value is not None else None


def _neg_pct(sentiment: dict[str, int]) -> float:
    total = sum(sentiment.values())
    return round(sentiment.get("negative", 0) / total * 100, 1) if total else 0.0


def _top_themes(session: Session, conds: list, n: int = 3) -> list[dict]:
    rows = session.execute(
        select(Review.theme, func.count(Review.id))
        .where(*conds, Review.theme.isnot(None))
        .group_by(Review.theme)
        .order_by(func.count(Review.id).desc())
        .limit(n)
    ).all()
    return [{"theme": t, "count": c} for t, c in rows]


def _brief(review: Review, limit: int = 280) -> dict:
    return {
        "id": str(review.id),
        "source": review.source,
        "rating": review.rating,
        "published_at": _iso(review.published_at),
        "sentiment": review.sentiment,
        "theme": review.theme,
        "problem": review.problem,
        "severity": review.severity,
        "text": review.text[:limit],
        "source_url": review.source_url,
        "is_demo": review.is_demo,
    }


def _problem_brief(p: Problem) -> dict:
    return {
        "id": str(p.id),
        "title": p.title,
        "theme": p.theme,
        "severity": p.severity,
        "frequency": p.frequency,
        "growth_rate": round(p.growth_rate, 3),
        "source_count": p.source_count,
        "evidence_strength": round(p.evidence_strength, 3),
        "status": p.status,
        "first_seen": _iso(p.first_seen),
        "last_seen": _iso(p.last_seen),
    }


# ---------------------------------------------------------------- tools
def search_reviews(
    session: Session,
    product: str | None = None,
    query: str = "",
    sentiment: str | None = None,
    source: str | None = None,
    theme: str | None = None,
    severity: str | None = None,
    days: int | None = None,
    limit: int = 8,
) -> dict:
    p = _get_product(session, product)
    if p is None:
        return dict(_NOT_FOUND)
    if not str(query).strip():
        return {"error": "query_required", "evidence_count": 0}
    rows, mode = search_service.search_reviews(
        session,
        p.id,
        str(query)[:300],
        limit=_int(limit, 8, 1, 15),
        sentiment=sentiment if sentiment in SENTIMENTS else None,
        source=str(source) if source else None,
        theme=str(theme) if theme else None,
        severity=severity if severity in SEVERITIES else None,
        days=_int(days, 0, 0, 540) or None,
    )
    return {
        "mode": mode,
        "count": len(rows),
        "reviews": [_brief(r) for r in rows],
        "review_ids": [str(r.id) for r in rows],
        "evidence_count": len(rows),
    }


def get_product_metrics(session: Session, product: str | None = None, days: int = 30) -> dict:
    p = _get_product(session, product)
    if p is None:
        return dict(_NOT_FOUND)
    days = _int(days, 30, 7, 365)
    now = datetime.now(UTC)
    recent_cut = now - timedelta(days=days)
    prior_cut = now - timedelta(days=2 * days)
    base = _live(p.id)

    total = _count(session, base)
    if total == 0:
        return {"product": p.slug, "total_reviews": 0, "review_ids": [], "evidence_count": 0}

    recent = _count(session, base + [Review.published_at >= recent_cut])
    prior = _count(
        session, base + [Review.published_at >= prior_cut, Review.published_at < recent_cut]
    )
    sentiment = _sentiment_counts(session, base)
    start, end = session.execute(
        select(func.min(Review.published_at), func.max(Review.published_at)).where(*base)
    ).one()
    demo = _count(session, base + [Review.is_demo.is_(True)])
    problems = session.scalars(
        select(Problem)
        .where(Problem.product_id == p.id, Problem.status != "resolved")
        .order_by(Problem.evidence_strength.desc())
        .limit(5)
    ).all()
    return {
        "product": p.slug,
        "window_days": days,
        "total_reviews": total,
        "reviews_in_window": recent,
        "reviews_in_prior_window": prior,
        "growth_pct": round(compute_growth_rate(recent, prior) * 100, 1),
        "sentiment_breakdown": sentiment,
        "negative_pct": _neg_pct(sentiment),
        "avg_rating": _avg_rating(session, base),
        "top_themes_in_window": _top_themes(session, base + [Review.published_at >= recent_cut], 5),
        "top_problems": [_problem_brief(x) for x in problems],
        "data_start": _iso(start),
        "data_end": _iso(end),
        "demo_share_pct": round(demo / total * 100, 1),
        "review_ids": [],
        "evidence_count": total,
    }


def get_theme_trend(
    session: Session, product: str | None = None, theme: str = "", weeks: int = 12
) -> dict:
    p = _get_product(session, product)
    if p is None:
        return dict(_NOT_FOUND)
    weeks = _int(weeks, 12, 2, 52)
    base = _live(p.id)
    available = list(
        session.scalars(select(Review.theme).where(*base, Review.theme.isnot(None)).distinct()).all()
    )
    wanted = _slug(str(theme))
    matched = next((t for t in available if t == wanted), None) or next(
        (t for t in available if wanted and (wanted in t or t in wanted)), None
    )
    if matched is None:
        return {
            "found": False,
            "theme": theme,
            "available_themes": sorted(available),
            "evidence_count": 0,
        }

    conds = base + [Review.theme == matched]
    now = datetime.now(UTC)
    since = now - timedelta(weeks=weeks)
    rows = session.execute(
        select(
            func.date_trunc("week", Review.published_at).label("wk"),
            func.count(Review.id),
            func.avg(Review.sentiment_score),
        )
        .where(*conds, Review.published_at >= since)
        .group_by("wk")
        .order_by("wk")
    ).all()
    weekly = [
        {
            "week": wk.date().isoformat(),
            "count": c,
            "avg_sentiment": round(float(a), 3) if a is not None else None,
        }
        for wk, c, a in rows
        if wk is not None
    ]
    recent = _count(session, conds + [Review.published_at >= now - timedelta(days=30)])
    prior = _count(
        session,
        conds
        + [
            Review.published_at >= now - timedelta(days=60),
            Review.published_at < now - timedelta(days=30),
        ],
    )
    total = _count(session, conds)
    samples = session.scalars(
        select(Review).where(*conds).order_by(Review.published_at.desc().nullslast()).limit(5)
    ).all()
    return {
        "found": True,
        "theme": matched,
        "theme_total": total,
        "weekly": weekly,
        "last_30_days": recent,
        "prior_30_days": prior,
        "growth_pct": round(compute_growth_rate(recent, prior) * 100, 1),
        "sentiment_breakdown": _sentiment_counts(session, conds),
        "sample_reviews": [_brief(r) for r in samples],
        "review_ids": [str(r.id) for r in samples],
        "evidence_count": total,
    }


def get_problem_evidence(
    session: Session, product: str | None = None, problem: str = ""
) -> dict:
    p = _get_product(session, product)
    if p is None:
        return dict(_NOT_FOUND)
    query = str(problem).strip()
    if not query:
        return {"error": "problem_required", "evidence_count": 0}

    found: Problem | None = None
    try:
        candidate = session.get(Problem, uuid.UUID(query))
        if candidate is not None and candidate.product_id == p.id:
            found = candidate
    except ValueError:
        pass
    if found is None:
        found = session.scalars(
            select(Problem)
            .where(Problem.product_id == p.id, Problem.title.ilike("%" + query + "%"))
            .order_by(Problem.evidence_strength.desc())
            .limit(1)
        ).first()
    if found is None:
        found = session.scalars(
            select(Problem)
            .where(Problem.product_id == p.id, Problem.theme == _slug(query))
            .order_by(Problem.evidence_strength.desc())
            .limit(1)
        ).first()
    if found is None:
        return {"found": False, "query": query, "evidence_count": 0}

    linked = [
        ProblemReview.problem_id == found.id,
        Review.is_duplicate.is_(False),
    ]
    reviews = session.scalars(
        select(Review)
        .join(ProblemReview, ProblemReview.review_id == Review.id)
        .where(*linked)
        .order_by(Review.published_at.desc().nullslast())
        .limit(6)
    ).all()
    sources = session.execute(
        select(Review.source, func.count(Review.id))
        .join(ProblemReview, ProblemReview.review_id == Review.id)
        .where(*linked)
        .group_by(Review.source)
    ).all()
    return {
        "found": True,
        "problem": _problem_brief(found),
        "source_breakdown": {s: c for s, c in sources},
        "sample_reviews": [_brief(r) for r in reviews],
        "review_ids": [str(r.id) for r in reviews],
        "evidence_count": found.frequency,
    }


def compare_products(session: Session, products: list[str] | str | None = None) -> dict:
    if isinstance(products, str):
        products = [products]
    slugs = [str(s) for s in (products or [])][:4] or [get_settings().default_product_slug]
    summaries: list[dict] = []
    missing: list[str] = []
    for slug in slugs:
        p = _get_product(session, slug)
        if p is None:
            missing.append(slug)
            continue
        conds = _live(p.id)
        sentiment = _sentiment_counts(session, conds)
        titles = session.scalars(
            select(Problem.title)
            .where(Problem.product_id == p.id)
            .order_by(Problem.evidence_strength.desc())
            .limit(3)
        ).all()
        summaries.append(
            {
                "product": p.slug,
                "name": p.name,
                "total_reviews": _count(session, conds),
                "avg_rating": _avg_rating(session, conds),
                "negative_pct": _neg_pct(sentiment),
                "sentiment_breakdown": sentiment,
                "top_problems": list(titles),
            }
        )
    out: dict[str, Any] = {
        "products": summaries,
        "not_found": missing,
        "review_ids": [],
        "evidence_count": sum(s["total_reviews"] for s in summaries),
    }
    if len(summaries) < 2:
        out["note"] = (
            "Only one product is available in the dataset, so there is nothing to compare it "
            "against. Ingest feedback for another product to enable comparisons."
        )
    return out


def get_source_breakdown(session: Session, product: str | None = None, days: int = 90) -> dict:
    p = _get_product(session, product)
    if p is None:
        return dict(_NOT_FOUND)
    days = _int(days, 90, 7, 540)
    conds = _live(p.id) + [Review.published_at >= datetime.now(UTC) - timedelta(days=days)]

    per: dict[str, dict] = {}
    for src, sentiment, count in session.execute(
        select(Review.source, Review.sentiment, func.count(Review.id))
        .where(*conds)
        .group_by(Review.source, Review.sentiment)
    ).all():
        entry = per.setdefault(src, {"total": 0, "sentiment": {}})
        entry["total"] += count
        if sentiment:
            entry["sentiment"][sentiment] = entry["sentiment"].get(sentiment, 0) + count
    ratings = {
        s: a
        for s, a in session.execute(
            select(Review.source, func.avg(Review.rating))
            .where(*conds, Review.rating.isnot(None))
            .group_by(Review.source)
        ).all()
    }
    top_theme: dict[str, tuple[str, int]] = {}
    for src, theme, count in session.execute(
        select(Review.source, Review.theme, func.count(Review.id))
        .where(*conds, Review.theme.isnot(None))
        .group_by(Review.source, Review.theme)
    ).all():
        if count > top_theme.get(src, ("", 0))[1]:
            top_theme[src] = (theme, count)

    sources = [
        {
            "source": src,
            "total": entry["total"],
            "negative_pct": _neg_pct(entry["sentiment"]),
            "avg_rating": round(float(ratings[src]), 2) if ratings.get(src) is not None else None,
            "top_theme": top_theme.get(src, (None, 0))[0],
        }
        for src, entry in per.items()
    ]
    sources.sort(key=lambda s: s["total"], reverse=True)
    return {
        "window_days": days,
        "sources": sources,
        "review_ids": [],
        "evidence_count": sum(s["total"] for s in sources),
    }


def get_recent_changes(
    session: Session, product: str | None = None, days: int = 120, window_days: int = 14
) -> dict:
    p = _get_product(session, product)
    if p is None:
        return dict(_NOT_FOUND)
    days = _int(days, 120, 7, 540)
    window = _int(window_days, 14, 3, 60)
    now = datetime.now(UTC)
    events = session.scalars(
        select(ProductEvent)
        .where(ProductEvent.product_id == p.id, ProductEvent.published_at >= now - timedelta(days=days))
        .order_by(ProductEvent.published_at.desc())
        .limit(3)
    ).all()

    out: list[dict] = []
    for event in events:
        after_end = min(now, event.published_at + timedelta(days=window))
        before_conds = _live(p.id) + [
            Review.published_at >= event.published_at - timedelta(days=window),
            Review.published_at < event.published_at,
        ]
        after_conds = _live(p.id) + [
            Review.published_at >= event.published_at,
            Review.published_at < after_end,
        ]
        before_n, after_n = _count(session, before_conds), _count(session, after_conds)
        before_sent = _sentiment_counts(session, before_conds)
        after_sent = _sentiment_counts(session, after_conds)
        after_days = max(0, (after_end - event.published_at).days)
        complete = event.published_at + timedelta(days=window) <= now
        if after_n > before_n:
            direction = "increased"
        elif after_n < before_n:
            direction = "decreased"
        else:
            direction = "was unchanged"
        statement = (
            f"In the {window} days before this event there were {before_n} reviews; in the "
            f"{after_days} days after there were {after_n}. Feedback volume {direction} after the "
            "event. This shows timing only, not cause."
        )
        if not complete:
            statement += " The after-window is still incomplete, so the counts are not comparable."
        out.append(
            {
                "id": str(event.id),
                "title": event.title,
                "event_type": event.event_type,
                "published_at": _iso(event.published_at),
                "is_demo": event.is_demo,
                "source_url": event.source_url,
                "before": {
                    "count": before_n,
                    "negative_pct": _neg_pct(before_sent),
                    "top_themes": _top_themes(session, before_conds),
                },
                "after": {
                    "count": after_n,
                    "negative_pct": _neg_pct(after_sent),
                    "top_themes": _top_themes(session, after_conds),
                },
                "window_complete": complete,
                "change_statement": statement,
            }
        )
    return {"events": out, "review_ids": [], "evidence_count": len(out)}


def get_review_by_id(session: Session, review_id: str = "") -> dict:
    try:
        rid = uuid.UUID(str(review_id))
    except ValueError:
        return {"error": "invalid_review_id", "evidence_count": 0}
    review = session.get(Review, rid)
    if review is None:
        return {"found": False, "evidence_count": 0}
    return {
        "found": True,
        "review": _brief(review, 1500),
        "review_ids": [str(review.id)],
        "evidence_count": 1,
    }


# ---------------------------------------------------------------- registry
TOOLS: dict[str, Callable[..., dict]] = {
    "search_reviews": search_reviews,
    "get_product_metrics": get_product_metrics,
    "get_theme_trend": get_theme_trend,
    "get_problem_evidence": get_problem_evidence,
    "compare_products": compare_products,
    "get_source_breakdown": get_source_breakdown,
    "get_recent_changes": get_recent_changes,
    "get_review_by_id": get_review_by_id,
}

TOOL_DOCS: dict[str, str] = {
    "search_reviews": "Find relevant reviews. args: query (required), sentiment, source, theme, severity, days, limit",
    "get_product_metrics": "Counts, sentiment, growth, top themes and top problems. args: days",
    "get_theme_trend": "Weekly trend for one theme. args: theme (required), weeks",
    "get_problem_evidence": "Evidence for one problem (title text, id, or theme). args: problem (required)",
    "compare_products": "Compare products. args: products (list of slugs)",
    "get_source_breakdown": "Volume and sentiment per source. args: days",
    "get_recent_changes": "Feedback before/after recent product events. args: days, window_days",
    "get_review_by_id": "Fetch one review. args: review_id (required)",
}


def run_tool(session: Session, name: str, args: dict | None) -> dict:
    fn = TOOLS.get(name)
    if fn is None:
        return {"error": f"unknown_tool:{name}", "evidence_count": 0}
    allowed = set(inspect.signature(fn).parameters) - {"session"}
    clean = {k: v for k, v in (args or {}).items() if k in allowed}
    try:
        return fn(session, **clean)
    except Exception as exc:  # one failing tool must not break the whole answer
        logger.warning("copilot_tool_failed", extra={"tool": name, "error_type": type(exc).__name__})
        try:
            session.rollback()
        except Exception:
            pass
        return {"error": f"tool_failed:{type(exc).__name__}", "evidence_count": 0}