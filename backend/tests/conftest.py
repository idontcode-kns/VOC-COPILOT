"""Shared pytest setup: --runslow flag, database fixtures, and a no-database override."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db.session import get_db, get_engine
from app.main import app
from app.models.product import Product


def pytest_addoption(parser):
    parser.addoption(
        "--runslow",
        action="store_true",
        default=False,
        help="run slow tests (they load the embedding model, downloading it on first use)",
    )


def pytest_collection_modifyitems(config, items):
    if config.getoption("--runslow"):
        return
    skip = pytest.mark.skip(reason="slow test: pass --runslow to run")
    for item in items:
        if "slow" in item.keywords:
            item.add_marker(skip)


def _seeded() -> bool:
    if not get_settings().database_url:
        return False
    try:
        engine = get_engine()
        if engine is None:
            return False
        with Session(engine) as session:
            return session.scalar(select(Product)) is not None
    except Exception:
        return False


@pytest.fixture(scope="session")
def seeded_db() -> bool:
    return _seeded()


@pytest.fixture
def db(seeded_db):
    """A real database session, or a skip when the database is not configured or not seeded."""
    if not seeded_db:
        pytest.skip("database not configured or not seeded (run scripts/seed.py)")
    with Session(get_engine()) as session:
        yield session


@pytest.fixture(scope="session")
def client() -> TestClient:
    return TestClient(app)


@pytest.fixture
def no_db():
    """Replace the database dependency so request validation can be tested without a database."""

    def fake():
        yield None

    app.dependency_overrides[get_db] = fake
    yield
    app.dependency_overrides.pop(get_db, None)