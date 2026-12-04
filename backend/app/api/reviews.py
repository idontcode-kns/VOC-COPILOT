import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import and_, func, select
from sqlalchemy.orm import Session

from app.api.deps import Pagination, page_meta, resolve_product
from app.db.session import get_db
from app.models.review import Review
from app.schemas.common import Paginated
from app.schemas.review import ReviewOut

router = APIRouter(prefix="/api/reviews", tags=["reviews"])


class ReviewFilters:
    def __init__(
        self,
        product: str | None = Query(None, description="Product slug or id"),
        source: str | None = None,
        sentiment: str | None = None,
        rating: int | None = Query(None, ge=1, le=5),
        theme: str | None = None,
        problem: str | None = None,
        severity: str | None = None,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
        language: str | None = None,
        version: str | None = None,
        platform: str | None = None,
        country: str | None = None,
        include_duplicates: bool = False,
    ):
        self.product = product
        self.source = source
        self.sentiment = sentiment
        self.rating = rating
        self.theme = theme
        self.problem = problem
        self.severity = severity
        self.date_from = date_from
        self.date_to = date_to
        self.language = language
        self.version = version
        self.platform = platform
        self.country = country
        self.include_duplicates = include_duplicates

    def apply(self, stmt, session: Session):
        conditions = []
        if self.product:
            product = resolve_product(session, self.product)
            conditions.append(Review.product_id == product.id)
        if self.source:
            conditions.append(Review.source == self.source)
        if self.sentiment:
            conditions.append(Review.sentiment == self.sentiment)
        if self.rating:
            conditions.append(Review.rating == self.rating)
        if self.theme:
            conditions.append(Review.theme == self.theme)
        if self.problem:
            conditions.append(Review.problem == self.problem)
        if self.severity:
            conditions.append(Review.severity == self.severity)
        if self.date_from:
            conditions.append(Review.published_at >= self.date_from)
        if self.date_to:
            conditions.append(Review.published_at <= self.date_to)
        if self.language:
            conditions.append(Review.language == self.language)
        if self.version:
            conditions.append(Review.version == self.version)
        if self.platform:
            conditions.append(Review.platform == self.platform)
        if self.country:
            conditions.append(Review.country == self.country)
        if not self.include_duplicates:
            conditions.append(Review.is_duplicate.is_(False))
        if conditions:
            stmt = stmt.where(and_(*conditions))
        return stmt


@router.get("", response_model=Paginated[ReviewOut])
def list_reviews(
    filters: ReviewFilters = Depends(ReviewFilters),
    pagination: Pagination = Depends(Pagination),
    session: Session = Depends(get_db),
):
    base = filters.apply(select(Review), session)
    total = session.scalar(select(func.count()).select_from(base.subquery())) or 0
    rows = session.scalars(
        base.order_by(Review.published_at.desc().nullslast())
        .offset(pagination.offset).limit(pagination.page_size)
    ).all()
    return Paginated(items=rows, meta=page_meta(pagination, total))


@router.get("/{review_id}", response_model=ReviewOut)
def get_review(review_id: uuid.UUID, session: Session = Depends(get_db)):
    review = session.get(Review, review_id)
    if review is None:
        raise HTTPException(status_code=404, detail="Review not found")
    return review