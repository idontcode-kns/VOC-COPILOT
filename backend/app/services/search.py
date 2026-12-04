"""Hybrid review search shared by the copilot: SQL filters + keyword (tsvector) + semantic (pgvector).

Semantic search is skipped when SEMANTIC_SEARCH_ENABLED=false (small hosts) or when embedding fails;
the result then comes from keyword search alone and the returned mode says so.
"""

from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy import func, literal_column, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models.review import Review
from app.services.embeddings import get_embedding_service
from app.utils.logging import get_logger

logger = get_logger("app.search")


def _conditions(
    product_id: UUID,
    sentiment: str | None,
    source: str | None,
    theme: str | None,
    severity: str | None,
    days: int | None,
) -> list:
    conds = [Review.product_id == product_id, Review.is_duplicate.is_(False)]
    if sentiment:
        conds.append(Review.sentiment == sentiment)
    if source:
        conds.append(Review.source == source)
    if theme:
        conds.append(Review.theme == theme)
    if severity:
        conds.append(Review.severity == severity)
    if days:
        conds.append(Review.published_at >= datetime.now(UTC) - timedelta(days=days))
    return conds


def _rrf(keyword_ids: list[UUID], semantic_ids: list[UUID], k: int = 60) -> dict[UUID, float]:
    scores: dict[UUID, float] = {}
    for ranked in (keyword_ids, semantic_ids):
        for rank, rid in enumerate(ranked):
            scores[rid] = scores.get(rid, 0.0) + 1.0 / (k + rank + 1)
    return scores


def _keyword(session: Session, conds: list, query: str, n: int) -> list[Review]:
    tsv = literal_column("reviews.search_tsv")
    tsq = func.plainto_tsquery("english", query)
    stmt = (
        select(Review)
        .where(*conds, tsv.op("@@")(tsq))
        .order_by(func.ts_rank(tsv, tsq).desc())
        .limit(n)
    )
    return list(session.scalars(stmt).all())


def _semantic(session: Session, conds: list, query: str, n: int) -> list[Review]:
    vector = get_embedding_service().encode([query])[0]
    stmt = (
        select(Review)
        .where(*conds, Review.embedding.isnot(None))
        .order_by(Review.embedding.cosine_distance(vector))
        .limit(n)
    )
    return list(session.scalars(stmt).all())


def search_reviews(
    session: Session,
    product_id: UUID,
    query: str,
    *,
    mode: str = "hybrid",
    limit: int = 8,
    sentiment: str | None = None,
    source: str | None = None,
    theme: str | None = None,
    severity: str | None = None,
    days: int | None = None,
) -> tuple[list[Review], str]:
    """Returns (reviews, mode_used). A disabled or failed semantic step degrades to keyword-only."""
    conds = _conditions(product_id, sentiment, source, theme, severity, days)
    n = max(limit * 3, 20)
    semantic_ok = get_settings().semantic_search_enabled
    keyword: list[Review] = []
    semantic: list[Review] = []
    used: list[str] = []

    if mode in ("hybrid", "keyword") or (mode == "semantic" and not semantic_ok):
        keyword = _keyword(session, conds, query, n)
        used.append("keyword")
    if mode in ("hybrid", "semantic") and semantic_ok:
        try:
            semantic = _semantic(session, conds, query, n)
            used.append("semantic")
        except Exception as exc:
            session.rollback()
            logger.warning("semantic_search_failed", extra={"error_type": type(exc).__name__})
            if not keyword:
                keyword = _keyword(session, conds, query, n)
                used.append("keyword")

    by_id = {r.id: r for r in keyword}
    by_id.update({r.id: r for r in semantic})
    fused = _rrf([r.id for r in keyword], [r.id for r in semantic])
    ordered = [by_id[rid] for rid in sorted(fused, key=lambda x: fused[x], reverse=True)]
    return ordered[:limit], "+".join(dict.fromkeys(used)) or "none" 