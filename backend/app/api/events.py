import uuid
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import and_, func, select
from sqlalchemy.orm import Session

from app.api.deps import Pagination, page_meta, resolve_product
from app.db.session import get_db
from app.models.event import ProductEvent
from app.models.review import Review
from app.schemas.common import Paginated
from app.schemas.event import EventOut

router = APIRouter(prefix="/api/events", tags=["events"])


class PeriodStats(BaseModel):
    start: datetime
    end: datetime
    days: int
    count: int
    per_day: float
    negative_pct: float
    avg_rating: float | None


class ChangeItem(BaseModel):
    label: str
    before: int
    after: int
    delta: int


class EventComparison(BaseModel):
    event: EventOut
    window_days: int
    window_complete: bool
    before: PeriodStats
    after: PeriodStats
    theme_changes: list[ChangeItem]
    problem_changes: list[ChangeItem]
    statement: str


@router.get("", response_model=Paginated[EventOut])
def list_events(
    product: str | None = Query(None),
    event_type: str | None = Query(None),
    date_from: datetime | None = Query(None),
    date_to: datetime | None = Query(None),
    pagination: Pagination = Depends(Pagination),
    session: Session = Depends(get_db),
):
    conditions = []
    if product:
        p = resolve_product(session, product)
        conditions.append(ProductEvent.product_id == p.id)
    if event_type:
        conditions.append(ProductEvent.event_type == event_type)
    if date_from:
        conditions.append(ProductEvent.published_at >= date_from)
    if date_to:
        conditions.append(ProductEvent.published_at <= date_to)

    base = select(ProductEvent)
    if conditions:
        base = base.where(and_(*conditions))

    total = session.scalar(select(func.count()).select_from(base.subquery())) or 0
    rows = session.scalars(
        base.order_by(ProductEvent.published_at.desc())
        .offset(pagination.offset)
        .limit(pagination.page_size)
    ).all()
    return Paginated(items=rows, meta=page_meta(pagination, total))


def _period(session: Session, product_id: uuid.UUID, start: datetime, end: datetime) -> PeriodStats:
    conds = [
        Review.product_id == product_id,
        Review.is_duplicate.is_(False),
        Review.published_at >= start,
        Review.published_at < end,
    ]
    count = session.scalar(select(func.count(Review.id)).where(*conds)) or 0
    negative = (
        session.scalar(select(func.count(Review.id)).where(*conds, Review.sentiment == "negative"))
        or 0
    )
    avg = session.scalar(select(func.avg(Review.rating)).where(*conds, Review.rating.isnot(None)))
    days = max(1, round((end - start).total_seconds() / 86400))
    return PeriodStats(
        start=start,
        end=end,
        days=days,
        count=count,
        per_day=round(count / days, 2),
        negative_pct=round(negative / count * 100, 1) if count else 0.0,
        avg_rating=round(float(avg), 2) if avg is not None else None,
    )


def _grouped(
    session: Session, product_id: uuid.UUID, column, start: datetime, end: datetime
) -> dict[str, int]:
    rows = session.execute(
        select(column, func.count(Review.id))
        .where(
            Review.product_id == product_id,
            Review.is_duplicate.is_(False),
            Review.published_at >= start,
            Review.published_at < end,
            column.isnot(None),
            column != "",
        )
        .group_by(column)
    ).all()
    return {str(label): count for label, count in rows}


def _changes(before: dict[str, int], after: dict[str, int], limit: int = 6) -> list[ChangeItem]:
    items = [
        ChangeItem(
            label=label,
            before=before.get(label, 0),
            after=after.get(label, 0),
            delta=after.get(label, 0) - before.get(label, 0),
        )
        for label in set(before) | set(after)
    ]
    items = [i for i in items if i.delta != 0]
    items.sort(key=lambda i: abs(i.delta), reverse=True)
    return items[:limit]


@router.get("/{event_id}/comparison", response_model=EventComparison)
def compare_event(
    event_id: uuid.UUID,
    window_days: int = Query(14, ge=3, le=60),
    session: Session = Depends(get_db),
):
    """Feedback in the window before vs after a product event. Timing only, never causal."""
    event = session.get(ProductEvent, event_id)
    if event is None:
        raise HTTPException(status_code=404, detail="Event not found")

    now = datetime.now(UTC)
    published = event.published_at
    before_start = published - timedelta(days=window_days)
    after_end = min(now, published + timedelta(days=window_days))
    complete = published + timedelta(days=window_days) <= now

    before = _period(session, event.product_id, before_start, published)
    after = _period(session, event.product_id, published, after_end)

    theme_changes = _changes(
        _grouped(session, event.product_id, Review.theme, before_start, published),
        _grouped(session, event.product_id, Review.theme, published, after_end),
    )
    problem_changes = _changes(
        _grouped(session, event.product_id, Review.problem, before_start, published),
        _grouped(session, event.product_id, Review.problem, published, after_end),
    )

    if after.per_day > before.per_day:
        direction = "increased"
    elif after.per_day < before.per_day:
        direction = "decreased"
    else:
        direction = "was unchanged"
    statement = (
        f"Feedback {direction} after the event: {before.count} reviews in the {before.days} days "
        f"before ({before.per_day}/day) versus {after.count} in the {after.days} days after "
        f"({after.per_day}/day). This shows timing only and does not establish cause."
    )
    if not complete:
        statement += " The after-window is not complete yet, so compare daily rates, not totals."

    return EventComparison(
        event=EventOut.model_validate(event),
        window_days=window_days,
        window_complete=complete,
        before=before,
        after=after,
        theme_changes=theme_changes,
        problem_changes=problem_changes,
        statement=statement,
    )