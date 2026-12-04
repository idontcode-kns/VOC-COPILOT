import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.schemas.review import ReviewOut


class ProblemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    product_id: uuid.UUID
    title: str
    description: str | None
    theme: str | None
    severity: str | None
    frequency: int
    growth_rate: float
    source_count: int
    recency_score: float
    evidence_strength: float
    ai_confidence: float | None
    first_seen: datetime | None
    last_seen: datetime | None
    status: str


class ProblemDetail(ProblemOut):
    source_breakdown: dict[str, int]
    sample_evidence: list[ReviewOut]