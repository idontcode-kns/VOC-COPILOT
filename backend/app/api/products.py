from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import resolve_product
from app.db.session import get_db
from app.models.event import ProductEvent
from app.models.problem import Problem
from app.models.product import Product
from app.models.review import Review
from app.models.theme import Theme
from app.schemas.product import ProductDetail, ProductOut

router = APIRouter(prefix="/api/products", tags=["products"])


@router.get("", response_model=list[ProductOut])
def list_products(session: Session = Depends(get_db)):
    return session.scalars(
        select(Product).order_by(Product.is_default.desc(), Product.name)
    ).all()


@router.get("/{id_or_slug}", response_model=ProductDetail)
def get_product(id_or_slug: str, session: Session = Depends(get_db)):
    product = resolve_product(session, id_or_slug)

    review_count = session.scalar(
        select(func.count(Review.id)).where(
            Review.product_id == product.id, Review.is_duplicate.is_(False)
        )
    ) or 0
    theme_count = session.scalar(
        select(func.count(Theme.id)).where(Theme.product_id == product.id)
    ) or 0
    problem_count = session.scalar(
        select(func.count(Problem.id)).where(Problem.product_id == product.id)
    ) or 0
    event_count = session.scalar(
        select(func.count(ProductEvent.id)).where(ProductEvent.product_id == product.id)
    ) or 0
    avg_rating = session.scalar(
        select(func.avg(Review.rating)).where(
            Review.product_id == product.id, Review.is_duplicate.is_(False), Review.rating.isnot(None)
        )
    )
    sentiment_rows = session.execute(
        select(Review.sentiment, func.count(Review.id))
        .where(Review.product_id == product.id, Review.is_duplicate.is_(False), Review.sentiment.isnot(None))
        .group_by(Review.sentiment)
    ).all()

    return ProductDetail(
        id=product.id, slug=product.slug, name=product.name, company=product.company,
        description=product.description, category=product.category, is_default=product.is_default,
        is_demo=product.is_demo, created_at=product.created_at,
        review_count=review_count, theme_count=theme_count, problem_count=problem_count,
        event_count=event_count,
        avg_rating=round(float(avg_rating), 2) if avg_rating is not None else None,
        sentiment_breakdown={s: c for s, c in sentiment_rows},
    )