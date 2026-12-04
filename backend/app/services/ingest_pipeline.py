"""Shared ingestion pipeline: validate -> normalize -> classify -> insert, with full run logging.

One bad record never stops a run: each insert is wrapped in a savepoint.
Duplicate handling, embeddings, and problem rebuilding happen afterwards in scripts/ingest.py.
"""

import re
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from app.ingestion.base import ConnectorError, RawRecord, SourceAdapter
from app.models.ingestion import IngestionRun
from app.models.product import Product, Source
from app.models.review import Review
from app.services.enrich import classify
from app.services.text_normalize import (
    compute_review_hash,
    is_valid_review_text,
    normalize_rating,
    normalize_source_name,
    normalize_whitespace,
)
from app.utils.logging import get_logger, log_event

logger = get_logger("app.ingest")

VALID_SENTIMENTS = {"positive", "negative", "neutral", "mixed"}
VALID_SEVERITIES = {"low", "medium", "high", "critical"}
_URL_RE = re.compile(r"^https?://", re.IGNORECASE)


@dataclass
class IngestStats:
    discovered: int = 0
    inserted: int = 0
    skipped: int = 0
    errors: int = 0
    error_samples: list[str] = field(default_factory=list)


def parse_datetime(value: datetime | str | None) -> datetime | None:
    if value is None or value == "":
        return None
    if isinstance(value, datetime):
        parsed = value
    else:
        try:
            parsed = datetime.fromisoformat(str(value).strip())
        except ValueError:
            return None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=UTC)


def _store_record(
    session: Session,
    product: Product,
    adapter: SourceAdapter,
    raw: RawRecord,
    theme_ids: dict[str, UUID],
    known_sources: set[str],
) -> str:
    text = normalize_whitespace(raw.text or "")
    if not is_valid_review_text(text):
        return "skipped"
    if not raw.source_id:
        raise ValueError("record has no source_id")

    source = normalize_source_name(raw.source or adapter.name)
    if source not in known_sources:
        session.execute(
            pg_insert(Source)
            .values(
                name=source,
                display_name=source.replace("_", " ").title(),
                support_level="OPTIONAL",
                requires_credentials=False,
                enabled=True,
                description="Auto-registered from imported data.",
            )
            .on_conflict_do_nothing()
        )
        known_sources.add(source)

    rating = normalize_rating(raw.rating)
    cls = classify(text, rating)
    labeled = raw.sentiment in VALID_SENTIMENTS
    sentiment = raw.sentiment if labeled else cls.sentiment
    score = raw.sentiment_score if labeled and raw.sentiment_score is not None else cls.score
    severity = raw.severity if raw.severity in VALID_SEVERITIES else (None if labeled else cls.severity)
    theme_slug = raw.theme or cls.theme
    url = raw.source_url if raw.source_url and _URL_RE.match(raw.source_url) else None

    values: dict[str, Any] = {
        "product_id": product.id,
        "source": source,
        "source_id": str(raw.source_id),
        "source_url": url,
        "company": product.company,
        "product": product.slug,
        "title": raw.title,
        "text": text,
        "rating": rating,
        "author": raw.author,
        "published_at": parse_datetime(raw.published_at),
        "language": raw.language or "en",
        "sentiment": sentiment,
        "sentiment_score": score,
        "theme_id": theme_ids.get(theme_slug) if theme_slug else None,
        "theme": theme_slug,
        "problem": raw.problem,
        "severity": severity,
        "confidence": None if labeled else cls.confidence,
        "version": raw.version,
        "country": raw.country,
        "platform": raw.platform,
        "helpful_count": max(0, int(raw.helpful_count or 0)),
        "review_hash": compute_review_hash(source=source, source_id=str(raw.source_id), text=text),
        "is_demo": raw.is_demo,
        "metadata": {
            "classified_by": "source_labels" if labeled else "rules",
            "ingested_via": adapter.name,
            **raw.extra,
        },
    }
    table = Review.__table__
    inserted_id = session.execute(
        pg_insert(table)
        .values(values)
        .on_conflict_do_nothing(index_elements=["product_id", "source", "source_id"])
        .returning(table.c.id)
    ).scalar_one_or_none()
    return "inserted" if inserted_id else "skipped"


def run_adapter(
    session: Session,
    product: Product,
    adapter: SourceAdapter,
    limit: int,
    theme_ids: dict[str, UUID],
) -> dict[str, Any]:
    started = datetime.now(UTC)
    check = adapter.check()
    run = IngestionRun(source=adapter.name, status="running", started_at=started)
    session.add(run)
    session.flush()

    if check.status != "ready":
        run.status = "disabled"
        run.finished_at = datetime.now(UTC)
        run.message = check.message
        run.details = {"configuration_required": check.configuration_required}
        session.commit()
        log_event(
            logger, "ingestion_finished", source=adapter.name, status="disabled",
            start_time=started.isoformat(), end_time=run.finished_at.isoformat(),
            records_discovered=0, records_inserted=0, records_skipped=0, errors=0,
        )
        return {
            "status": "disabled",
            "source": adapter.name,
            "records_collected": 0,
            "message": check.message,
            "configuration_required": check.configuration_required,
            "run_id": str(run.id),
        }

    stats = IngestStats()
    fatal: str | None = None
    known_sources = set(session.scalars(select(Source.name)).all())

    try:
        for raw in adapter.fetch(limit):
            stats.discovered += 1
            try:
                with session.begin_nested():
                    outcome = _store_record(session, product, adapter, raw, theme_ids, known_sources)
                if outcome == "inserted":
                    stats.inserted += 1
                else:
                    stats.skipped += 1
            except Exception as exc:  # one bad record must not stop the run
                stats.errors += 1
                if len(stats.error_samples) < 5:
                    stats.error_samples.append(f"{type(exc).__name__}: {str(exc)[:120]}")
    except ConnectorError as exc:
        fatal = str(exc)
    except Exception as exc:
        fatal = f"Unexpected connector failure ({type(exc).__name__})"

    if fatal and stats.inserted == 0:
        status = "failed"
    elif fatal or stats.errors:
        status = "partial"
    else:
        status = "success"

    finished = datetime.now(UTC)
    message = fatal or (
        f"{stats.inserted} inserted, {stats.skipped} skipped, {stats.errors} errors"
    )
    run.status = status
    run.finished_at = finished
    run.records_discovered = stats.discovered
    run.records_inserted = stats.inserted
    run.records_skipped = stats.skipped
    run.errors = stats.errors
    run.message = message
    run.details = {"error_samples": stats.error_samples}
    session.commit()

    log_event(
        logger, "ingestion_finished", source=adapter.name, status=status,
        start_time=started.isoformat(), end_time=finished.isoformat(),
        records_discovered=stats.discovered, records_inserted=stats.inserted,
        records_skipped=stats.skipped, errors=stats.errors,
    )
    return {
        "status": status,
        "source": adapter.name,
        "records_collected": stats.inserted,
        "records_discovered": stats.discovered,
        "records_skipped": stats.skipped,
        "errors": stats.errors,
        "message": message,
        "configuration_required": [],
        "run_id": str(run.id),
    }