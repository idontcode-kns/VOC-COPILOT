"""Health endpoints. /health always returns HTTP 200 so hosting health checks pass;
the JSON body says whether the system is fully ready ("ok") or "degraded".
/health/live never touches the database (use it for hosting health checks)."""

import time
from typing import Any

from fastapi import APIRouter
from sqlalchemy import text

import app.models  # noqa: F401  (registers all tables on Base.metadata)
from app import __version__
from app.ai.gemini import AI_METRICS
from app.config import get_settings
from app.db.base import Base
from app.db.session import get_engine
from app.utils.logging import get_logger
from app.utils.metrics import snapshot

router = APIRouter(tags=["health"])
logger = get_logger("app.health")
_STARTED = time.time()

_DIM_SQL = text(
    """
    select a.atttypmod
    from pg_attribute a
    join pg_class c on c.oid = a.attrelid
    join pg_namespace n on n.oid = c.relnamespace
    where n.nspname = 'public' and c.relname = 'reviews' and a.attname = 'embedding'
    """
)

_RUNS_SQL = text(
    """
    select source, status, started_at, finished_at, records_inserted,
           records_skipped, duplicates, errors
    from ingestion_runs
    order by started_at desc
    limit 5
    """
)


@router.get("/health/live")
def live() -> dict[str, str]:
    """Liveness only: the process is up. Does not touch the database."""
    return {"status": "alive"}


@router.get("/health")
def health() -> dict[str, Any]:
    settings = get_settings()
    expected_tables = sorted(Base.metadata.tables.keys())
    database: dict[str, Any] = {
        "configured": False,
        "connected": False,
        "pgvector": False,
        "vector_dimension": None,
        "vector_dimension_matches": False,
        "tables_expected": len(expected_tables),
        "tables_present": 0,
        "missing_tables": expected_tables,
        "error": None,
    }
    recent_runs: list[dict[str, Any]] = []

    engine = get_engine()
    if engine is not None:
        database["configured"] = True
        try:
            with engine.connect() as conn:
                conn.execute(text("select 1"))
                database["connected"] = True
                database["pgvector"] = bool(
                    conn.execute(
                        text("select exists(select 1 from pg_extension where extname = 'vector')")
                    ).scalar()
                )
                present = {
                    row[0]
                    for row in conn.execute(
                        text("select tablename from pg_tables where schemaname = 'public'")
                    )
                }
                missing = [t for t in expected_tables if t not in present]
                database["missing_tables"] = missing
                database["tables_present"] = len(expected_tables) - len(missing)
                if "reviews" in present:
                    dim = conn.execute(_DIM_SQL).scalar()
                    database["vector_dimension"] = dim
                    database["vector_dimension_matches"] = dim == settings.embedding_dim
                if "ingestion_runs" in present:
                    for row in conn.execute(_RUNS_SQL).all():
                        recent_runs.append(
                            {
                                "source": row[0],
                                "status": row[1],
                                "started_at": row[2].isoformat() if row[2] else None,
                                "finished_at": row[3].isoformat() if row[3] else None,
                                "records_inserted": row[4],
                                "records_skipped": row[5],
                                "duplicates": row[6],
                                "errors": row[7],
                            }
                        )
        except Exception as exc:  # never leak connection details
            database["error"] = type(exc).__name__
            logger.warning("health_db_check_failed", extra={"error_type": type(exc).__name__})

    ready = (
        database["connected"]
        and database["pgvector"]
        and not database["missing_tables"]
        and database["vector_dimension_matches"]
    )
    return {
        "status": "ok" if ready else "degraded",
        "version": __version__,
        "environment": settings.app_env,
        "uptime_seconds": round(time.time() - _STARTED, 1),
        "database": database,
        "features": {
            "gemini_configured": settings.gemini_configured,
            "gemini_model": settings.gemini_model,
            "semantic_search_enabled": settings.semantic_search_enabled,
            "embedding_model": settings.embedding_model,
            "embedding_dimension": settings.embedding_dim,
            "logfire_configured": bool(settings.logfire_token),
        },
        "metrics": {
            "requests": snapshot(),
            "ai": dict(AI_METRICS),
        },
        "ingestion": {"recent_runs": recent_runs},
    }