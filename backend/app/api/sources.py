"""Source registry (with connector readiness), per-source detail, and filter option lists."""

from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import resolve_product
from app.config import get_settings
from app.db.session import get_db
from app.ingestion.registry import get_adapter
from app.models.problem import Problem
from app.models.product import Source
from app.models.review import Review

router = APIRouter(prefix="/api/sources", tags=["sources"])
filters_router = APIRouter(prefix="/api/filters", tags=["filters"])


class SourceInfo(BaseModel):
    name: str
    display_name: str
    support_level: str
    enabled: bool
    requires_credentials: bool
    description: str | None
    status: str
    message: str
    configuration_required: list[str]
    review_count: int


class CountItem(BaseModel):
    label: str
    count: int


class SourceTrendPoint(BaseModel):
    date: str
    total: int
    negative: int


class SourceDetail(BaseModel):
    source: str
    days: int
    total: int
    themes: list[CountItem]
    problems: list[CountItem]
    trend: list[SourceTrendPoint]


class FilterOptions(BaseModel):
    sources: list[str]
    themes: list[str]
    problems: list[str]
    languages: list[str]
    versions: list[str]
    platforms: list[str]
    countries: list[str]


@router.get("", response_model=list[SourceInfo])
def list_sources(product: str | None = Query(None), session: Session = Depends(get_db)):
    p = resolve_product(session, product or get_settings().default_product_slug)
    counts = {
        source: count
        for source, count in session.execute(
            select(Review.source, func.count(Review.id))
            .where(Review.product_id == p.id, Review.is_duplicate.is_(False))
            .group_by(Review.source)
        ).all()
    }
    out: list[SourceInfo] = []
    for src in session.scalars(select(Source).order_by(Source.display_name)).all():
        try:
            check = get_adapter(src.name).check()
            status, message = check.status, check.message
            missing = list(check.configuration_required)
        except KeyError:
            status = "unknown"
            message = "No connector adapter is registered for this source."
            missing = []
        out.append(
            SourceInfo(
                name=src.name,
                display_name=src.display_name,
                support_level=src.support_level,
                enabled=src.enabled,
                requires_credentials=src.requires_credentials,
                description=src.description,
                status=status,
                message=message,
                configuration_required=missing,
                review_count=counts.get(src.name, 0),
            )
        )
    return out


@router.get("/{name}/detail", response_model=SourceDetail)
def source_detail(
    name: str,
    product: str | None = Query(None),
    days: int = Query(90, ge=7, le=540),
    session: Session = Depends(get_db),
):
    if session.get(Source, name) is None:
        raise HTTPException(status_code=404, detail=f"Source '{name}' not found")
    p = resolve_product(session, product or get_settings().default_product_slug)
    since = datetime.now(UTC) - timedelta(days=days)
    conds = [
        Review.product_id == p.id,
        Review.source == name,
        Review.is_duplicate.is_(False),
        Review.published_at >= since,
    ]
    total = session.scalar(select(func.count(Review.id)).where(*conds)) or 0

    themes = session.execute(
        select(Review.theme, func.count(Review.id))
        .where(*conds, Review.theme.isnot(None))
        .group_by(Review.theme)
        .order_by(func.count(Review.id).desc())
        .limit(6)
    ).all()
    problems = session.execute(
        select(Review.problem, func.count(Review.id))
        .where(*conds, Review.problem.isnot(None), Review.problem != "")
        .group_by(Review.problem)
        .order_by(func.count(Review.id).desc())
        .limit(6)
    ).all()

    day = func.date_trunc("day", Review.published_at)
    trend_rows = session.execute(
        select(
            day,
            func.count(Review.id),
            func.count(Review.id).filter(Review.sentiment == "negative"),
        )
        .where(*conds)
        .group_by(day)
        .order_by(day)
    ).all()

    return SourceDetail(
        source=name,
        days=days,
        total=total,
        themes=[CountItem(label=str(t), count=c) for t, c in themes],
        problems=[CountItem(label=str(t), count=c) for t, c in problems],
        trend=[
            SourceTrendPoint(date=d.date().isoformat(), total=c, negative=n)
            for d, c, n in trend_rows
            if d is not None
        ],
    )


def _distinct(session: Session, column, product_id) -> list[str]:
    rows = session.scalars(
        select(column)
        .where(Review.product_id == product_id, column.isnot(None), column != "")
        .distinct()
        .order_by(column)
    ).all()
    return [str(r) for r in rows]


@filters_router.get("", response_model=FilterOptions)
def filter_options(product: str | None = Query(None), session: Session = Depends(get_db)):
    p = resolve_product(session, product or get_settings().default_product_slug)
    problems = session.scalars(
        select(Problem.title).where(Problem.product_id == p.id).order_by(Problem.title)
    ).all()
    return FilterOptions(
        sources=_distinct(session, Review.source, p.id),
        themes=_distinct(session, Review.theme, p.id),
        problems=[str(t) for t in problems],
        languages=_distinct(session, Review.language, p.id),
        versions=_distinct(session, Review.version, p.id),
        platforms=_distinct(session, Review.platform, p.id),
        countries=_distinct(session, Review.country, p.id),
    )