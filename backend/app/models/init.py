"""Import every model so Base.metadata knows all tables."""

from app.models.event import ProductEvent
from app.models.ingestion import IngestionRun
from app.models.insight import Insight, InsightEvidence, Investigation
from app.models.problem import Problem, ProblemReview
from app.models.product import Product, Source
from app.models.review import Review, ReviewDuplicate
from app.models.theme import Theme

__all__ = [
    "IngestionRun",
    "Insight",
    "InsightEvidence",
    "Investigation",
    "Problem",
    "ProblemReview",
    "Product",
    "ProductEvent",
    "Review",
    "ReviewDuplicate",
    "Source",
    "Theme",
]