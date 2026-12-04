"""Idempotent seed script: loads demo data into the database.

Safe to run repeatedly:
  - products/themes/sources are get-or-created by their unique slug/name.
  - product_events are upserted on (product_id, title, published_at).
  - reviews are inserted once on (product_id, source, source_id); existing rows are left alone.
  - problems are recomputed from current review data each run (upsert on
    (product_id, title)), so counts always reflect what is actually in the DB.

Usage (from repo root, venv active):
    python scripts\\seed.py
"""

import csv
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import UUID

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from sqlalchemy import or_, select, update  # noqa: E402
from sqlalchemy.dialects.postgresql import insert as pg_insert  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from app.config import get_settings  # noqa: E402
from app.db.session import get_engine  # noqa: E402
from app.models.event import ProductEvent  # noqa: E402
from app.models.problem import Problem, ProblemReview  # noqa: E402
from app.models.product import Product, Source  # noqa: E402
from app.models.review import Review, ReviewDuplicate  # noqa: E402
from app.models.theme import Theme  # noqa: E402
from app.services.dedup import (  # noqa: E402
    DedupCandidate,
    find_exact_duplicates,
    find_semantic_duplicates,
)
from app.services.embeddings import get_embedding_service  # noqa: E402
from app.services.evidence import (  # noqa: E402
    EvidenceInput,
    compute_evidence_strength,
    compute_growth_rate,
)
from app.services.text_normalize import (  # noqa: E402
    compute_review_hash,
    is_valid_review_text,
    normalize_rating,
    normalize_source_name,
    normalize_whitespace,
)

DATA_DIR = ROOT / "data"
INSERT_CHUNK = 200

THEMES = [
    ("performance", "Performance"), ("reliability", "Reliability"), ("ux", "UX"),
    ("authentication", "Authentication"), ("pricing", "Pricing"), ("accuracy", "Accuracy"),
    ("ai-quality", "AI Quality"), ("integrations", "Integrations"),
    ("office-integration", "Office Integration"), ("mobile-experience", "Mobile Experience"),
    ("desktop-experience", "Desktop Experience"), ("developer-experience", "Developer Experience"),
    ("privacy", "Privacy"), ("enterprise-controls", "Enterprise Controls"),
    ("usage-limits", "Usage Limits"), ("notifications", "Notifications"), ("search", "Search"),
    ("context-retention", "Context Retention"),
]

SOURCES = [
    ("google_play", "Google Play", "OPTIONAL", False,
     "Unofficial scraper of public app reviews (google-play-scraper). Off unless "
     "ENABLE_GOOGLE_PLAY=true; may conflict with Google's terms."),
    ("youtube", "YouTube", "SUPPORTED_WITH_USER_API_KEY", True,
     "Comments via the YouTube Data API. Requires YOUTUBE_API_KEY."),
    ("reddit", "Reddit", "SUPPORTED_WITH_USER_API_KEY", True,
     "Posts/comments via Reddit's API. Requires REDDIT_CLIENT_ID and REDDIT_CLIENT_SECRET."),
    ("github", "GitHub", "SUPPORTED_DIRECTLY", False,
     "Public issues via the GitHub REST API. GITHUB_TOKEN is optional (raises rate limits)."),
    ("web", "Web", "SUPPORTED_WITH_AUTHORIZATION", False,
     "Public web pages the operator has the right to collect from. Verify permission per site."),
    ("local_import", "Local CSV/JSON", "DEMO_ONLY", False,
     "Local file ingestion. Used for the demo dataset and manual imports."),
]


def get_or_create_product(session: Session) -> Product:
    settings = get_settings()
    slug = settings.default_product_slug
    product = session.scalar(select(Product).where(Product.slug == slug))
    if product:
        return product
    product = Product(
        slug=slug, name="Microsoft Copilot", company="Microsoft",
        description="AI assistant across Microsoft 365, Windows, Edge, and mobile.",
        category="AI Assistant", is_default=True, is_demo=True,
    )
    session.add(product)
    session.flush()
    return product


def upsert_sources(session: Session) -> None:
    for name, display, level, needs_creds, desc in SOURCES:
        stmt = (
            pg_insert(Source)
            .values(name=name, display_name=display, support_level=level,
                    requires_credentials=needs_creds, description=desc, enabled=True)
            .on_conflict_do_update(
                index_elements=[Source.name],
                set_={"display_name": display, "support_level": level,
                      "requires_credentials": needs_creds, "description": desc},
            )
        )
        session.execute(stmt)


def upsert_themes(session: Session, product_id: UUID) -> dict[str, UUID]:
    theme_ids: dict[str, UUID] = {}
    for slug, name in THEMES:
        stmt = (
            pg_insert(Theme)
            .values(product_id=product_id, slug=slug, name=name, is_ai_generated=False)
            .on_conflict_do_update(
                index_elements=[Theme.product_id, Theme.slug], set_={"name": name}
            )
            .returning(Theme.id)
        )
        theme_ids[slug] = session.execute(stmt).scalar_one()
    return theme_ids


def load_events(session: Session, product_id: UUID) -> int:
    path = DATA_DIR / "demo_events.csv"
    if not path.exists():
        print(f"WARN: {path} not found. Run scripts\\generate_demo_data.py first.")
        return 0
    count = 0
    with path.open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            published_at = datetime.fromisoformat(row["published_at"])
            stmt = (
                pg_insert(ProductEvent)
                .values(
                    product_id=product_id,
                    title=row["title"],
                    description=row["description"] or None,
                    event_type=row["event_type"],
                    published_at=published_at,
                    source_url=row["source_url"] or None,
                    source_name=row["source_name"] or None,
                    is_demo=row["is_demo"].lower() == "true",
                )
                .on_conflict_do_update(
                    index_elements=[
                        ProductEvent.product_id, ProductEvent.title, ProductEvent.published_at
                    ],
                    set_={"description": row["description"] or None},
                )
            )
            session.execute(stmt)
            count += 1
    return count


def load_reviews(
    session: Session, product_id: UUID, theme_ids: dict[str, UUID]
) -> tuple[int, int, int]:
    """Returns (newly_inserted, skipped_invalid, already_present)."""
    path = DATA_DIR / "demo_reviews.csv"
    if not path.exists():
        print(f"WARN: {path} not found. Run scripts\\generate_demo_data.py first.")
        return 0, 0, 0

    batch: list[dict] = []
    skipped = 0
    with path.open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            text = normalize_whitespace(row["text"])
            if not is_valid_review_text(text):
                skipped += 1
                continue
            source = normalize_source_name(row["source"])
            theme_slug = row["theme"] or None
            batch.append(dict(
                product_id=product_id,
                source=source,
                source_id=row["source_id"],
                source_url=row["source_url"] or None,
                company=row["company"] or None,
                product=row["product"] or None,
                title=row["title"] or None,
                text=text,
                rating=normalize_rating(row["rating"]),
                author=row["author"] or None,
                published_at=datetime.fromisoformat(row["published_at"]),
                language=row["language"] or "en",
                sentiment=row["sentiment"] or None,
                sentiment_score=float(row["sentiment_score"]) if row["sentiment_score"] else None,
                theme_id=theme_ids.get(theme_slug),
                theme=theme_slug,
                problem=row["problem"] or None,
                severity=row["severity"] or None,
                version=row["version"] or None,
                country=row["country"] or None,
                platform=row["platform"] or None,
                helpful_count=int(row["helpful_count"] or 0),
                review_hash=compute_review_hash(
                    source=source, source_id=row["source_id"], text=text
                ),
                is_demo=row["is_demo"].lower() == "true",
            ))

    table = Review.__table__
    inserted = 0
    for start in range(0, len(batch), INSERT_CHUNK):
        chunk = batch[start:start + INSERT_CHUNK]
        result = session.execute(
            pg_insert(table)
            .values(chunk)
            .on_conflict_do_nothing(index_elements=["product_id", "source", "source_id"])
        )
        inserted += result.rowcount or 0
        session.commit()
    return inserted, skipped, len(batch) - inserted


def embed_missing_reviews(session: Session, product_id: UUID) -> int:
    rows = session.execute(
        select(Review.id, Review.text)
        .where(Review.product_id == product_id, Review.embedding.is_(None))
    ).all()
    if not rows:
        return 0
    service = get_embedding_service()
    done = 0
    for start in range(0, len(rows), INSERT_CHUNK):
        chunk = rows[start:start + INSERT_CHUNK]
        vectors = service.encode([r.text for r in chunk])
        for row, vector in zip(chunk, vectors, strict=True):
            session.execute(
                update(Review)
                .where(Review.id == row.id)
                .values(embedding=vector, embedding_model=service.model_name)
            )
        session.commit()
        done += len(chunk)
    return done


def run_dedup(session: Session, product_id: UUID) -> tuple[int, int]:
    # Reset only rows that currently carry duplicate flags (avoids rewriting every row).
    session.execute(
        update(Review)
        .where(
            Review.product_id == product_id,
            or_(Review.is_duplicate.is_(True), Review.duplicate_group.isnot(None)),
        )
        .values(is_duplicate=False, duplicate_group=None)
    )
    session.execute(
        ReviewDuplicate.__table__.delete().where(
            ReviewDuplicate.review_id.in_(
                select(Review.id).where(Review.product_id == product_id)
            )
        )
    )

    rows = session.execute(
        select(Review.id, Review.review_hash, Review.theme, Review.published_at, Review.embedding)
        .where(Review.product_id == product_id)
    ).all()
    candidates = [
        DedupCandidate(id=r.id, review_hash=r.review_hash, theme=r.theme,
                       published_at=r.published_at, embedding=r.embedding)
        for r in rows
    ]

    exact = find_exact_duplicates(candidates)
    already_duplicate_ids = {d.duplicate_id for d in exact}
    remaining = [c for c in candidates if c.id not in already_duplicate_ids]
    semantic = find_semantic_duplicates(remaining)
    results = exact + semantic

    if results:
        by_canonical: dict[UUID, list[UUID]] = {}
        for r in results:
            by_canonical.setdefault(r.canonical_id, []).append(r.duplicate_id)

        # One UPDATE per canonical review instead of one per duplicate.
        for canonical_id, dup_ids in by_canonical.items():
            session.execute(
                update(Review)
                .where(Review.id.in_(dup_ids))
                .values(is_duplicate=True, duplicate_group=canonical_id)
            )
        # Canonical rows carry their own id as the group id (one statement).
        session.execute(
            update(Review)
            .where(Review.id.in_(list(by_canonical)), Review.duplicate_group.is_(None))
            .values(duplicate_group=Review.id)
        )
        link_rows = [
            dict(review_id=r.duplicate_id, duplicate_of_id=r.canonical_id,
                 method=r.method, similarity=r.similarity)
            for r in results
        ]
        for start in range(0, len(link_rows), INSERT_CHUNK):
            session.execute(
                pg_insert(ReviewDuplicate)
                .values(link_rows[start:start + INSERT_CHUNK])
                .on_conflict_do_nothing()
            )
    return len(exact), len(semantic)


def rebuild_problems(session: Session, product_id: UUID, theme_ids: dict[str, UUID]) -> int:
    now = datetime.now(UTC)
    cutoff_recent = now - timedelta(days=30)
    cutoff_prior = now - timedelta(days=60)

    rows = session.execute(
        select(
            Review.id, Review.problem, Review.theme, Review.source,
            Review.published_at, Review.severity, Review.sentiment_score,
        ).where(
            Review.product_id == product_id,
            Review.problem.isnot(None),
            Review.problem != "",
            Review.is_duplicate.is_(False),
        )
    ).all()

    groups: dict[str, list] = {}
    for r in rows:
        groups.setdefault(r.problem, []).append(r)

    created = 0
    for title, members in groups.items():
        theme_slug = members[0].theme
        severity = members[0].severity
        dates = [m.published_at for m in members if m.published_at]
        recent = [m for m in members if m.published_at and m.published_at >= cutoff_recent]
        prior = [
            m for m in members
            if m.published_at and cutoff_prior <= m.published_at < cutoff_recent
        ]
        distinct_sources = {m.source for m in members}
        negative_ratio = sum(1 for m in members if (m.sentiment_score or 0) < 0) / len(members)

        evidence = compute_evidence_strength(EvidenceInput(
            review_count=len(members),
            distinct_sources=len(distinct_sources),
            negative_ratio=negative_ratio,
            most_recent=max(dates) if dates else None,
            oldest=min(dates) if dates else None,
            now=now,
        ))
        growth = compute_growth_rate(len(recent), len(prior))
        status = "emerging" if growth > 0.5 and len(members) < 20 else (
            "active" if evidence >= 0.5 else "monitoring"
        )
        recency = round(len(recent) / max(1, len(members)), 4)

        stmt = (
            pg_insert(Problem)
            .values(
                product_id=product_id, title=title, theme_id=theme_ids.get(theme_slug),
                theme=theme_slug, severity=severity, frequency=len(members),
                growth_rate=growth, source_count=len(distinct_sources),
                recency_score=recency, evidence_strength=evidence,
                first_seen=min(dates) if dates else None,
                last_seen=max(dates) if dates else None,
                status=status,
            )
            .on_conflict_do_update(
                index_elements=[Problem.product_id, Problem.title],
                set_={
                    "frequency": len(members), "growth_rate": growth,
                    "source_count": len(distinct_sources),
                    "recency_score": recency, "evidence_strength": evidence,
                    "first_seen": min(dates) if dates else None,
                    "last_seen": max(dates) if dates else None,
                    "status": status,
                },
            )
            .returning(Problem.id)
        )
        problem_id = session.execute(stmt).scalar_one()
        created += 1

        member_ids = [m.id for m in members]
        # Only touch reviews whose problem link actually changes.
        session.execute(
            update(Review)
            .where(Review.id.in_(member_ids), Review.problem_id.is_distinct_from(problem_id))
            .values(problem_id=problem_id)
        )
        session.execute(
            ProblemReview.__table__.delete().where(ProblemReview.problem_id == problem_id)
        )
        link_rows = [dict(problem_id=problem_id, review_id=mid) for mid in member_ids]
        for start in range(0, len(link_rows), INSERT_CHUNK):
            session.execute(
                pg_insert(ProblemReview)
                .values(link_rows[start:start + INSERT_CHUNK])
                .on_conflict_do_nothing()
            )
    return created


def main() -> int:
    settings = get_settings()
    if not settings.sqlalchemy_url:
        print("FAIL: DATABASE_URL is not set.")
        return 1
    engine = get_engine()
    if engine is None:
        print("FAIL: could not create database engine.")
        return 1

    with Session(engine) as session:
        product = get_or_create_product(session)
        upsert_sources(session)
        theme_ids = upsert_themes(session, product.id)
        session.commit()
        print(f"PASS: product '{product.slug}' ready, {len(theme_ids)} themes ready")

        events_loaded = load_events(session, product.id)
        session.commit()
        print(f"PASS: {events_loaded} product events loaded")

        inserted, skipped, existing = load_reviews(session, product.id, theme_ids)
        print(
            f"PASS: {inserted} new reviews inserted, {existing} already present, "
            f"{skipped} skipped (invalid text)"
        )

        embedded = embed_missing_reviews(session, product.id)
        session.commit()
        print(f"PASS: {embedded} reviews embedded")

        exact_dupes, semantic_dupes = run_dedup(session, product.id)
        session.commit()
        print(f"PASS: dedup found {exact_dupes} exact + {semantic_dupes} semantic duplicates")

        problems = rebuild_problems(session, product.id, theme_ids)
        session.commit()
        print(f"PASS: {problems} problems computed from evidence")

    print("PASS: seed complete")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())