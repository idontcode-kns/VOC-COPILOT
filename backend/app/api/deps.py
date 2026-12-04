"""Shared FastAPI dependencies: pagination and product resolution."""

import uuid

from fastapi import HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.product import Product
from app.schemas.common import PageMeta


class Pagination:
    def __init__(
        self,
        page: int = Query(1, ge=1, description="1-indexed page number"),
        page_size: int = Query(20, ge=1, le=100),
    ):
        self.page = page
        self.page_size = page_size
        self.offset = (page - 1) * page_size


def page_meta(pagination: Pagination, total: int) -> PageMeta:
    pages = (total + pagination.page_size - 1) // pagination.page_size if pagination.page_size else 0
    return PageMeta(page=pagination.page, page_size=pagination.page_size, total=total, pages=pages)


def resolve_product(session: Session, id_or_slug: str) -> Product:
    """Look up a product by UUID or by slug. Raises 404 if not found."""
    product: Product | None = None
    try:
        product = session.get(Product, uuid.UUID(id_or_slug))
    except ValueError:
        product = session.scalar(select(Product).where(Product.slug == id_or_slug))
    if product is None:
        raise HTTPException(status_code=404, detail=f"Product '{id_or_slug}' not found")
    return product