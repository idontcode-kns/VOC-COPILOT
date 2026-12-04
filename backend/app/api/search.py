import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, literal_column, select
from sqlalchemy.orm import Session

from app.api.deps import Pagination, page_meta, resolve_product
from app.api.reviews import ReviewFilters
from app.config import get_settings
from app.db.session import get_db
from app.models.review import Review
from app.schemas.search import SearchResponse, SearchResultItem
from app.services.embeddings import get_embedding_service
from app.utils.logging import get_logger

router = APIRouter(prefix="/api/search", tags=["search"])
logger = get_logger("app.api.search")


def _reciprocal_rank_fusion(
    keyword_ids: list[uuid.UUID], semantic_ids: list[uuid.UUID], k: int = 60
) -> dict[uuid.UUID, float]:
    scores: dict[uuid.UUID, float] = {}
    for ranked in (keyword_ids, semantic_ids):
        for rank, rid in enumerate(ranked):
            scores[rid] = scores.get(rid, 0.0) + 1.0 / (k + rank + 1)
    return scores


@router.get("", response_model=SearchResponse)
def search(
    q: str | None = Query(None, min_length=1, max_length=300),
    mode: str = Query("hybrid", pattern="^(hybrid|keyword|semantic|sql)$"),
    filters: ReviewFilters = Depends(ReviewFilters),
    pagination: Pagination = Depends(Pagination),
    session: Session = Depends(get_db),
):
    """SQL filters always apply. With a query, results combine keyword (tsvector) and semantic
    (pgvector) ranking. If semantic search is disabled or fails, it degrades to keyword only."""
    effective_mode = mode if q else "sql"
    if effective_mode in ("hybrid", "semantic") and not get_settings().semantic_search_enabled:
        effective_mode = "keyword"

    base = filters.apply(select(Review), session)
    product_id = resolve_product(session, filters.product).id if filters.product else None

    if effective_mode == "sql":
        total = session.scalar(select(func.count()).select_from(base.subquery())) or 0
        rows = session.scalars(
            base.order_by(Review.published_at.desc().nullslast())
            .offset(pagination.offset)
            .limit(pagination.page_size)
        ).all()
        return SearchResponse(
            product_id=product_id,
            query=q,
            mode="sql",
            meta=page_meta(pagination, total),
            items=[SearchResultItem.model_validate(r) for r in rows],
        )

    fetch_n = max(pagination.page_size * 3, 30)
    keyword_rows: list[Review] = []
    semantic_rows: list[Review] = []
    used_semantic = False

    def run_keyword() -> list[Review]:
        tsv = literal_column("reviews.search_tsv")
        tsq = func.plainto_tsquery("english", q)
        stmt = (
            base.where(tsv.op("@@")(tsq))
            .order_by(func.ts_rank(tsv, tsq).desc())
            .limit(fetch_n)
        )
        return list(session.scalars(stmt).all())

    if effective_mode in ("keyword", "hybrid"):
        keyword_rows = run_keyword()

    if effective_mode in ("semantic", "hybrid"):
        try:
            vector = get_embedding_service().encode([q])[0]
            stmt = (
                base.where(Review.embedding.isnot(None))
                .order_by(Review.embedding.cosine_distance(vector))
                .limit(fetch_n)
            )
            semantic_rows = list(session.scalars(stmt).all())
            used_semantic = True
        except Exception as exc:  # embedding or vector failure must not break search
            session.rollback()
            logger.warning("semantic_search_failed", extra={"error_type": type(exc).__name__})
            if effective_mode == "semantic":
                keyword_rows = run_keyword()

    if effective_mode == "hybrid" and used_semantic:
        by_id = {r.id: r for r in keyword_rows}
        by_id.update({r.id: r for r in semantic_rows})
        fused = _reciprocal_rank_fusion([r.id for r in keyword_rows], [r.id for r in semantic_rows])
        ordered = [by_id[rid] for rid in sorted(fused, key=lambda rid: fused[rid], reverse=True)]
        reported = "hybrid"
    elif used_semantic:
        ordered = semantic_rows
        reported = "semantic"
    else:
        ordered = keyword_rows
        reported = "keyword"

    total = len(ordered)
    page_slice = ordered[pagination.offset : pagination.offset + pagination.page_size]
    return SearchResponse(
        product_id=product_id,
        query=q,
        mode=reported,
        meta=page_meta(pagination, total),
        items=[SearchResultItem.model_validate(r) for r in page_slice],
    )