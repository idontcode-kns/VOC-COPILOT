from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import resolve_product
from app.config import get_settings
from app.db.session import get_db
from app.models.event import ProductEvent
from app.models.problem import Problem
from app.models.review import Review
from app.schemas.analytics import (
    OverviewResponse,
    ProblemsAnalyticsResponse,
    SentimentResponse,
    SourceBreakdownItem,
    SourcesResponse,
    ThemeAnalyticsItem,
    ThemesAnalyticsResponse,
    TrendPoint,
    TrendsResponse,
)
from app.services.evidence import compute_growth_rate

router = APIRouter(prefix="/api/analytics", tags=["analytics"])


def _product(session: Session, product: str | None):
    settings = get_settings()
    return resolve_product(session, product or settings.default_product_slug)


@router.get("/overview", response_model=OverviewResponse)
def overview(product: str | None = Query(None), session: Session = Depends(get_db)):
    p = _product(session, product)
    now = datetime.now(UTC)
    recent_cut = now - timedelta(days=30)
    prior_cut = now - timedelta(days=60)

    total = session.scalar(
        select(func.count(Review.id)).where(Review.product_id == p.id, Review.is_duplicate.is_(False))
    ) or 0
    recent = session.scalar(
        select(func.count(Review.id)).where(
            Review.product_id == p.id, Review.is_duplicate.is_(False), Review.published_at >= recent_cut
        )
    ) or 0
    prior = session.scalar(
        select(func.count(Review.id)).where(
            Review.product_id == p.id, Review.is_duplicate.is_(False),
            Review.published_at >= prior_cut, Review.published_at < recent_cut,
        )
    ) or 0
    growth = compute_growth_rate(recent, prior) * 100

    sentiment_rows = session.execute(
        select(Review.sentiment, func.count(Review.id))
        .where(Review.product_id == p.id, Review.is_duplicate.is_(False), Review.sentiment.isnot(None))
        .group_by(Review.sentiment)
    ).all()
    sentiment_breakdown = {s: c for s, c in sentiment_rows}

    theme_rows = session.execute(
        select(Review.theme, func.count(Review.id))
        .where(Review.product_id == p.id, Review.is_duplicate.is_(False), Review.theme.isnot(None))
        .group_by(Review.theme).order_by(func.count(Review.id).desc()).limit(5)
    ).all()
    top_themes = [{"theme": t, "count": c} for t, c in theme_rows]

    emerging = session.scalar(
        select(func.count(Problem.id)).where(Problem.product_id == p.id, Problem.status == "emerging")
    ) or 0

    source_rows = session.execute(
        select(Review.source, func.count(Review.id))
        .where(Review.product_id == p.id, Review.is_duplicate.is_(False))
        .group_by(Review.source)
    ).all()
    source_distribution = {s: c for s, c in source_rows}

    recent_feedback = session.scalars(
        select(Review).where(Review.product_id == p.id, Review.is_duplicate.is_(False))
        .order_by(Review.published_at.desc().nullslast()).limit(5)
    ).all()
    recent_events = session.scalars(
        select(ProductEvent).where(ProductEvent.product_id == p.id)
        .order_by(ProductEvent.published_at.desc()).limit(3)
    ).all()
    avg_rating = session.scalar(
        select(func.avg(Review.rating)).where(
            Review.product_id == p.id, Review.is_duplicate.is_(False), Review.rating.isnot(None)
        )
    )

    return OverviewResponse(
        product_id=p.id, total_feedback=total, feedback_growth_pct=round(growth, 2),
        sentiment_breakdown=sentiment_breakdown, top_themes=top_themes,
        emerging_problems_count=emerging, source_distribution=source_distribution,
        recent_feedback=recent_feedback, recent_events=recent_events,
        avg_rating=round(float(avg_rating), 2) if avg_rating is not None else None,
    )


@router.get("/trends", response_model=TrendsResponse)
def trends(
    product: str | None = Query(None), days: int = Query(90, ge=7, le=540),
    session: Session = Depends(get_db),
):
    p = _product(session, product)
    since = datetime.now(UTC) - timedelta(days=days)
    rows = session.execute(
        select(
            func.date_trunc("day", Review.published_at).label("day"),
            Review.sentiment,
            func.count(Review.id),
        )
        .where(Review.product_id == p.id, Review.is_duplicate.is_(False), Review.published_at >= since)
        .group_by("day", Review.sentiment)
        .order_by("day")
    ).all()

    buckets: dict[str, dict[str, int]] = {}
    for day, sentiment, count in rows:
        if day is None:
            continue
        key = day.date().isoformat()
        bucket = buckets.setdefault(key, {"positive": 0, "negative": 0, "neutral": 0, "mixed": 0})
        if sentiment in bucket:
            bucket[sentiment] = count

    points = [TrendPoint(date=k, total=sum(v.values()), **v) for k, v in sorted(buckets.items())]
    return TrendsResponse(product_id=p.id, interval="day", points=points)


@router.get("/sources", response_model=SourcesResponse)
def sources(product: str | None = Query(None), session: Session = Depends(get_db)):
    p = _product(session, product)
    now = datetime.now(UTC)
    recent_cut = now - timedelta(days=30)
    prior_cut = now - timedelta(days=60)

    source_names = session.scalars(
        select(Review.source).where(Review.product_id == p.id).distinct()
    ).all()

    items = []
    for src in source_names:
        total = session.scalar(
            select(func.count(Review.id)).where(
                Review.product_id == p.id, Review.source == src, Review.is_duplicate.is_(False)
            )
        ) or 0
        sentiment_rows = session.execute(
            select(Review.sentiment, func.count(Review.id)).where(
                Review.product_id == p.id, Review.source == src,
                Review.is_duplicate.is_(False), Review.sentiment.isnot(None),
            ).group_by(Review.sentiment)
        ).all()
        sentiment_breakdown = {s: c for s, c in sentiment_rows}
        avg_rating = session.scalar(
            select(func.avg(Review.rating)).where(
                Review.product_id == p.id, Review.source == src, Review.rating.isnot(None)
            )
        )
        top_theme_row = session.execute(
            select(Review.theme, func.count(Review.id)).where(
                Review.product_id == p.id, Review.source == src, Review.theme.isnot(None)
            ).group_by(Review.theme).order_by(func.count(Review.id).desc()).limit(1)
        ).first()
        top_theme = top_theme_row[0] if top_theme_row else None
        recent = session.scalar(
            select(func.count(Review.id)).where(
                Review.product_id == p.id, Review.source == src, Review.published_at >= recent_cut
            )
        ) or 0
        prior = session.scalar(
            select(func.count(Review.id)).where(
                Review.product_id == p.id, Review.source == src,
                Review.published_at >= prior_cut, Review.published_at < recent_cut,
            )
        ) or 0
        growth = compute_growth_rate(recent, prior) * 100
        items.append(SourceBreakdownItem(
            source=src, total=total, sentiment_breakdown=sentiment_breakdown,
            avg_rating=round(float(avg_rating), 2) if avg_rating is not None else None,
            top_theme=top_theme, growth_pct=round(growth, 2),
        ))
    items.sort(key=lambda i: i.total, reverse=True)
    return SourcesResponse(product_id=p.id, sources=items)


@router.get("/sentiment", response_model=SentimentResponse)
def sentiment(
    product: str | None = Query(None), days: int = Query(90, ge=7, le=540),
    session: Session = Depends(get_db),
):
    p = _product(session, product)
    rows = session.execute(
        select(Review.sentiment, func.count(Review.id)).where(
            Review.product_id == p.id, Review.is_duplicate.is_(False), Review.sentiment.isnot(None)
        ).group_by(Review.sentiment)
    ).all()
    breakdown = {s: c for s, c in rows}
    total = sum(breakdown.values()) or 1
    percentages = {s: round(c / total * 100, 2) for s, c in breakdown.items()}
    trend_response = trends(product=product, days=days, session=session)
    return SentimentResponse(
        product_id=p.id, breakdown=breakdown, percentages=percentages, trend=trend_response.points
    )


@router.get("/themes", response_model=ThemesAnalyticsResponse)
def themes_analytics(product: str | None = Query(None), session: Session = Depends(get_db)):
    p = _product(session, product)
    now = datetime.now(UTC)
    recent_cut = now - timedelta(days=30)
    prior_cut = now - timedelta(days=60)

    theme_names = session.scalars(
        select(Review.theme).where(Review.product_id == p.id, Review.theme.isnot(None)).distinct()
    ).all()

    items = []
    for th in theme_names:
        count = session.scalar(
            select(func.count(Review.id)).where(
                Review.product_id == p.id, Review.theme == th, Review.is_duplicate.is_(False)
            )
        ) or 0
        avg_sent = session.scalar(
            select(func.avg(Review.sentiment_score)).where(
                Review.product_id == p.id, Review.theme == th, Review.is_duplicate.is_(False)
            )
        )
        recent = session.scalar(
            select(func.count(Review.id)).where(
                Review.product_id == p.id, Review.theme == th, Review.published_at >= recent_cut
            )
        ) or 0
        prior = session.scalar(
            select(func.count(Review.id)).where(
                Review.product_id == p.id, Review.theme == th,
                Review.published_at >= prior_cut, Review.published_at < recent_cut,
            )
        ) or 0
        growth = compute_growth_rate(recent, prior) * 100
        items.append(ThemeAnalyticsItem(
            theme=th, review_count=count,
            avg_sentiment_score=round(float(avg_sent), 4) if avg_sent is not None else None,
            growth_pct=round(growth, 2),
        ))
    items.sort(key=lambda i: i.review_count, reverse=True)
    return ThemesAnalyticsResponse(product_id=p.id, themes=items)


@router.get("/problems", response_model=ProblemsAnalyticsResponse)
def problems_analytics(product: str | None = Query(None), session: Session = Depends(get_db)):
    p = _product(session, product)
    rows = session.scalars(
        select(Problem).where(Problem.product_id == p.id).order_by(Problem.evidence_strength.desc())
    ).all()
    return ProblemsAnalyticsResponse(product_id=p.id, problems=rows)