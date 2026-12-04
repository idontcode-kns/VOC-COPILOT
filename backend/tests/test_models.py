from app.config import EMBEDDING_DIM
from app.db.base import Base
import app.models  # noqa: F401

EXPECTED_TABLES = {
    "products",
    "sources",
    "themes",
    "problems",
    "reviews",
    "review_duplicates",
    "problem_reviews",
    "product_events",
    "insights",
    "insight_evidence",
    "investigations",
    "ingestion_runs",
}


def test_all_tables_registered():
    assert set(Base.metadata.tables) == EXPECTED_TABLES


def test_review_has_required_columns():
    cols = set(Base.metadata.tables["reviews"].columns.keys())
    required = {
        "id", "source", "source_id", "source_url", "company", "product", "title", "text",
        "rating", "author", "published_at", "collected_at", "language", "sentiment",
        "sentiment_score", "theme", "problem", "severity", "embedding", "metadata",
        "version", "country", "platform", "helpful_count", "review_hash",
        "duplicate_group", "confidence", "evidence_strength",
    }
    assert required <= cols


def test_embedding_dimension_constant():
    embedding = Base.metadata.tables["reviews"].columns["embedding"]
    assert embedding.type.dim == EMBEDDING_DIM == 384