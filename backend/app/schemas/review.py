import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ReviewOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    product_id: uuid.UUID
    source: str
    source_id: str
    source_url: str | None
    company: str | None
    product: str | None
    title: str | None
    text: str
    rating: int | None
    author: str | None
    published_at: datetime | None
    collected_at: datetime
    language: str
    sentiment: str | None
    sentiment_score: float | None
    theme: str | None
    problem: str | None
    severity: str | None
    feature: str | None
    intent: str | None
    confidence: float | None
    evidence_strength: float | None
    version: str | None
    country: str | None
    platform: str | None
    helpful_count: int
    is_duplicate: bool
    is_demo: bool