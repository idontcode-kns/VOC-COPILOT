"""Lazy database engine. The app starts and /health works even if DATABASE_URL is unset."""

from collections.abc import Iterator
from functools import lru_cache

from fastapi import HTTPException
from sqlalchemy import Engine, create_engine, event
from sqlalchemy.orm import Session, sessionmaker

from app.config import get_settings


@lru_cache
def get_engine() -> Engine | None:
    settings = get_settings()
    url = settings.sqlalchemy_url
    if not url:
        return None
    engine = create_engine(
        url,
        pool_size=settings.db_pool_size,
        max_overflow=2,
        pool_pre_ping=True,
        pool_recycle=300,
        connect_args={
            "connect_timeout": 30,
            # TCP keepalives stop routers/poolers from silently dropping long-lived connections
            "keepalives": 1,
            "keepalives_idle": 30,
            "keepalives_interval": 10,
            "keepalives_count": 5,
        },
    )

    @event.listens_for(engine, "connect")
    def _set_statement_timeout(dbapi_connection, _record):  # type: ignore[no-untyped-def]
        # Free-tier Postgres can be slow on bulk writes; allow up to 5 minutes per statement.
        with dbapi_connection.cursor() as cursor:
            cursor.execute("set statement_timeout = '300s'")
        dbapi_connection.commit()

    return engine


@lru_cache
def _session_factory() -> sessionmaker[Session] | None:
    engine = get_engine()
    if engine is None:
        return None
    return sessionmaker(bind=engine, expire_on_commit=False)


def get_db() -> Iterator[Session]:
    """FastAPI dependency yielding a DB session, or 503 if the database is not configured."""
    factory = _session_factory()
    if factory is None:
        raise HTTPException(
            status_code=503,
            detail="Database is not configured. Set DATABASE_URL in .env.",
        )
    with factory() as session:
        yield session