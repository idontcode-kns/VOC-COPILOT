import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ProductOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    slug: str
    name: str
    company: str
    description: str | None
    category: str | None
    is_default: bool
    is_demo: bool
    created_at: datetime


class ProductDetail(ProductOut):
    review_count: int
    theme_count: int
    problem_count: int
    event_count: int
    avg_rating: float | None
    sentiment_breakdown: dict[str, int]