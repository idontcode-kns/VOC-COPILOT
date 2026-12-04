import uuid

from pydantic import BaseModel

from app.schemas.event import EventOut
from app.schemas.problem import ProblemOut
from app.schemas.review import ReviewOut


class OverviewResponse(BaseModel):
    product_id: uuid.UUID
    total_feedback: int
    feedback_growth_pct: float | None
    sentiment_breakdown: dict[str, int]
    top_themes: list[dict]
    emerging_problems_count: int
    source_distribution: dict[str, int]
    recent_feedback: list[ReviewOut]
    recent_events: list[EventOut]
    avg_rating: float | None


class TrendPoint(BaseModel):
    date: str
    total: int
    positive: int
    negative: int
    neutral: int
    mixed: int


class TrendsResponse(BaseModel):
    product_id: uuid.UUID
    interval: str
    points: list[TrendPoint]


class SourceBreakdownItem(BaseModel):
    source: str
    total: int
    sentiment_breakdown: dict[str, int]
    avg_rating: float | None
    top_theme: str | None
    growth_pct: float | None


class SourcesResponse(BaseModel):
    product_id: uuid.UUID
    sources: list[SourceBreakdownItem]


class SentimentResponse(BaseModel):
    product_id: uuid.UUID
    breakdown: dict[str, int]
    percentages: dict[str, float]
    trend: list[TrendPoint]


class ThemeAnalyticsItem(BaseModel):
    theme: str
    review_count: int
    avg_sentiment_score: float | None
    growth_pct: float | None


class ThemesAnalyticsResponse(BaseModel):
    product_id: uuid.UUID
    themes: list[ThemeAnalyticsItem]


class ProblemsAnalyticsResponse(BaseModel):
    product_id: uuid.UUID
    problems: list[ProblemOut]