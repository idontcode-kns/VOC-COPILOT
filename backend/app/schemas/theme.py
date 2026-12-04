import uuid

from pydantic import BaseModel, ConfigDict

from app.schemas.problem import ProblemOut
from app.schemas.review import ReviewOut


class ThemeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    product_id: uuid.UUID
    slug: str
    name: str
    description: str | None
    is_ai_generated: bool


class ThemeAnalytics(ThemeOut):
    review_count: int
    avg_sentiment_score: float | None
    problem_count: int


class ThemeDetail(ThemeAnalytics):
    related_problems: list[ProblemOut]
    sample_reviews: list[ReviewOut]