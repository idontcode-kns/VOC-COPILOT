import pytest
from sqlalchemy import text

from app.config import get_settings
from app.db.session import get_engine

pytestmark = pytest.mark.skipif(
    not get_settings().database_url, reason="DATABASE_URL not configured"
)


def test_database_connection():
    engine = get_engine()
    assert engine is not None
    with engine.connect() as conn:
        assert conn.execute(text("select 1")).scalar() == 1


def test_pgvector_extension_installed():
    engine = get_engine()
    with engine.connect() as conn:
        exists = conn.execute(
            text("select exists(select 1 from pg_extension where extname = 'vector')")
        ).scalar()
    assert exists is True