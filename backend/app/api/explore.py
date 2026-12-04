"""Breakdowns that power the theme and problem detail panels: sources, sentiment, weekly trend."""

import uuid
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.problem import Problem, ProblemReview
from app.models.review import Review
from app.models.theme import Theme

router = APIRouter(prefix="/api/explore", tags=["explore"])


class WeekPoint(BaseModel):
    week: str
    count: int
    negative: int


class ExploreBreakdown(BaseModel):
    total: int
    demo_count: int
    source_breakdown: dict[str, int]
    theme_breakdown: dict[str, int]
    sentiment_breakdown: dict[str, int]
    weekly: list[WeekPoint]
    first_published: datetime | None
    last_published: datetime | None


def _breakdown(session: Session, conds: list, weeks: int) -> ExploreBreakdown:
    total = session.scalar(select(func.count(Review.id)).where(*conds)) or 0
    demo = (
        session.scalar(select(func.count(Review.id)).where(*conds, Review.is_demo.is_(True))) or 0
    )

    def grouped(column) -> dict[str, int]:
        rows = session.execute(
            select(column, func.count(Review.id))
            .where(*conds, column.isnot(None))
            .group_by(column)
        ).all()
        return {str(label): count for label, count in rows}

    since = datetime.now(UTC) - timedelta(weeks=weeks)
    week = func.date_trunc("week", Review.published_at)
    rows = session.execute(
        select(
            week,
            func.count(Review.id),
            func.count(Review.id).filter(Review.sentiment == "negative"),
        )
        .where(*conds, Review.published_at >= since)
        .group_by(week)
        .order_by(week)
    ).all()
    first, last = session.execute(
        select(func.min(Review.published_at), func.max(Review.published_at)).where(*conds)
    ).one()

    return ExploreBreakdown(
        total=total,
        demo_count=demo,
        source_breakdown=grouped(Review.source),
        theme_breakdown=grouped(Review.theme),
        sentiment_breakdown=grouped(Review.sentiment),
        weekly=[
            WeekPoint(week=w.date().isoformat(), count=c, negative=n)
            for w, c, n in rows
            if w is not None
        ],
        first_published=first,
        last_published=last,
    )


@router.get("/theme/{theme_id}", response_model=ExploreBreakdown)
def explore_theme(
    theme_id: uuid.UUID,
    weeks: int = Query(26, ge=4, le=78),
    session: Session = Depends(get_db),
):
    theme = session.get(Theme, theme_id)
    if theme is None:
        raise HTTPException(status_code=404, detail="Theme not found")
    conds = [Review.theme_id == theme.id, Review.is_duplicate.is_(False)]
    return _breakdown(session, conds, weeks)


@router.get("/problem/{problem_id}", response_model=ExploreBreakdown)
def explore_problem(
    problem_id: uuid.UUID,
    weeks: int = Query(26, ge=4, le=78),
    session: Session = Depends(get_db),
):
    problem = session.get(Problem, problem_id)
    if problem is None:
        raise HTTPException(status_code=404, detail="Problem not found")
    conds = [
        Review.is_duplicate.is_(False),
        Review.id.in_(
            select(ProblemReview.review_id).where(ProblemReview.problem_id == problem.id)
        ),
    ]
    return _breakdown(session, conds, weeks)