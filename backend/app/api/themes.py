import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import resolve_product
from app.db.session import get_db
from app.models.problem import Problem
from app.models.review import Review
from app.models.theme import Theme
from app.schemas.theme import ThemeAnalytics, ThemeDetail

router = APIRouter(prefix="/api/themes", tags=["themes"])


def _theme_stats(session: Session, theme: Theme) -> tuple[int, float | None, int]:
    review_count = session.scalar(
        select(func.count(Review.id)).where(Review.theme_id == theme.id, Review.is_duplicate.is_(False))
    ) or 0
    avg_sentiment = session.scalar(
        select(func.avg(Review.sentiment_score)).where(
            Review.theme_id == theme.id, Review.is_duplicate.is_(False)
        )
    )
    problem_count = session.scalar(
        select(func.count(Problem.id)).where(Problem.theme_id == theme.id)
    ) or 0
    return review_count, (round(float(avg_sentiment), 4) if avg_sentiment is not None else None), problem_count


@router.get("", response_model=list[ThemeAnalytics])
def list_themes(product: str | None = Query(None), session: Session = Depends(get_db)):
    stmt = select(Theme)
    if product:
        p = resolve_product(session, product)
        stmt = stmt.where(Theme.product_id == p.id)
    themes = session.scalars(stmt.order_by(Theme.name)).all()

    out = []
    for t in themes:
        review_count, avg_sentiment, problem_count = _theme_stats(session, t)
        out.append(ThemeAnalytics(
            id=t.id, product_id=t.product_id, slug=t.slug, name=t.name,
            description=t.description, is_ai_generated=t.is_ai_generated,
            review_count=review_count, avg_sentiment_score=avg_sentiment, problem_count=problem_count,
        ))
    out.sort(key=lambda i: i.review_count, reverse=True)
    return out


@router.get("/{theme_id}", response_model=ThemeDetail)
def get_theme(theme_id: uuid.UUID, session: Session = Depends(get_db)):
    theme = session.get(Theme, theme_id)
    if theme is None:
        raise HTTPException(status_code=404, detail="Theme not found")

    review_count, avg_sentiment, problem_count = _theme_stats(session, theme)
    related_problems = session.scalars(
        select(Problem).where(Problem.theme_id == theme.id).order_by(Problem.evidence_strength.desc())
    ).all()
    sample_reviews = session.scalars(
        select(Review).where(Review.theme_id == theme.id, Review.is_duplicate.is_(False))
        .order_by(Review.published_at.desc().nullslast()).limit(5)
    ).all()

    return ThemeDetail(
        id=theme.id, product_id=theme.product_id, slug=theme.slug, name=theme.name,
        description=theme.description, is_ai_generated=theme.is_ai_generated,
        review_count=review_count, avg_sentiment_score=avg_sentiment, problem_count=problem_count,
        related_problems=related_problems, sample_reviews=sample_reviews,
    )