"""Fill in missing analysis on existing reviews, in batches.

Usage (repo root, venv active):
    python scripts\\backfill.py
    python scripts\\backfill.py --only classify embedding --batch-size 100

Steps:
  classify   rule-based sentiment / theme / severity for rows missing them
  embedding  local embeddings for rows with no vector
  metadata   provenance stamp for rows whose metadata is empty
  problem    recompute duplicates and problem records from current data
"""

import argparse
import sys
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
sys.path.insert(0, str(ROOT / "scripts"))

from sqlalchemy import func, or_, select, text, update  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from app.config import get_settings  # noqa: E402
from app.db.session import get_engine  # noqa: E402
from app.models.review import Review  # noqa: E402
from app.services.embeddings import get_embedding_service  # noqa: E402
from app.services.enrich import classify  # noqa: E402
from seed import get_or_create_product, rebuild_problems, run_dedup, upsert_themes  # noqa: E402

STEPS = ["classify", "embedding", "metadata", "problem"]


def classify_missing(session: Session, product_id, theme_ids, batch_size: int) -> int:
    table = Review.__table__
    last = UUID(int=0)
    updated = 0
    stamp = datetime.now(UTC).isoformat()
    while True:
        rows = session.execute(
            select(Review.id, Review.text, Review.rating, Review.sentiment,
                   Review.theme, Review.severity, Review.meta)
            .where(Review.product_id == product_id,
                   or_(Review.sentiment.is_(None), Review.theme.is_(None)),
                   Review.id > last)
            .order_by(Review.id).limit(batch_size)
        ).all()
        if not rows:
            break
        for row in rows:
            last = row.id
            cls = classify(row.text, row.rating)
            values: dict = {}
            if row.sentiment is None:
                values.update(sentiment=cls.sentiment, sentiment_score=cls.score, confidence=cls.confidence)
                if row.severity is None and cls.severity:
                    values["severity"] = cls.severity
            if row.theme is None and cls.theme:
                values["theme"] = cls.theme
                values["theme_id"] = theme_ids.get(cls.theme)
            if not values:
                continue
            meta = dict(row.meta or {})
            meta.setdefault("classified_by", "rules")
            meta["backfilled_classification_at"] = stamp
            values["metadata"] = meta
            session.execute(table.update().where(table.c.id == row.id).values(values))
            updated += 1
        session.commit()
    return updated


def embed_missing(session: Session, product_id, batch_size: int) -> int:
    service = get_embedding_service()
    done = 0
    while True:
        rows = session.execute(
            select(Review.id, Review.text)
            .where(Review.product_id == product_id, Review.embedding.is_(None))
            .order_by(Review.id).limit(batch_size)
        ).all()
        if not rows:
            break
        vectors = service.encode([r.text for r in rows])
        for row, vector in zip(rows, vectors, strict=True):
            session.execute(
                update(Review).where(Review.id == row.id)
                .values(embedding=vector, embedding_model=service.model_name)
            )
        session.commit()
        done += len(rows)
    return done


def fill_metadata(session: Session, product_id, batch_size: int) -> int:
    table = Review.__table__
    stamp = datetime.now(UTC).isoformat()
    done = 0
    while True:
        ids = session.scalars(
            select(Review.id)
            .where(Review.product_id == product_id, text("metadata = '{}'::jsonb"))
            .limit(batch_size)
        ).all()
        if not ids:
            break
        session.execute(
            table.update().where(table.c.id.in_(ids)).values({"metadata": {"backfilled_at": stamp}})
        )
        session.commit()
        done += len(ids)
    return done


def main() -> int:
    parser = argparse.ArgumentParser(description="Backfill missing review analysis.")
    parser.add_argument("--only", nargs="+", choices=STEPS, default=STEPS)
    parser.add_argument("--batch-size", type=int, default=200)
    args = parser.parse_args()

    if not get_settings().sqlalchemy_url:
        print("FAIL: DATABASE_URL is not set.")
        return 1
    engine = get_engine()
    if engine is None:
        print("FAIL: could not create database engine.")
        return 1

    failed = False
    with Session(engine) as session:
        product = get_or_create_product(session)
        theme_ids = upsert_themes(session, product.id)
        session.commit()

        for step in [s for s in STEPS if s in args.only]:
            try:
                if step == "classify":
                    print(f"PASS: classify updated {classify_missing(session, product.id, theme_ids, args.batch_size)} reviews")
                elif step == "embedding":
                    print(f"PASS: embedded {embed_missing(session, product.id, args.batch_size)} reviews")
                elif step == "metadata":
                    print(f"PASS: metadata filled on {fill_metadata(session, product.id, args.batch_size)} reviews")
                elif step == "problem":
                    exact, semantic = run_dedup(session, product.id)
                    problems = rebuild_problems(session, product.id, theme_ids)
                    session.commit()
                    unlabeled = session.scalar(
                        select(func.count(Review.id)).where(
                            Review.product_id == product.id,
                            Review.is_duplicate.is_(False),
                            or_(Review.problem.is_(None), Review.problem == ""),
                        )
                    ) or 0
                    print(f"PASS: dedup {exact}+{semantic}, {problems} problems refreshed")
                    print(f"NOTE: {unlabeled} reviews have no problem label; assigning problems to unlabeled text arrives in Milestone 5")
            except Exception as exc:
                session.rollback()
                failed = True
                print(f"FAIL: step '{step}' stopped ({type(exc).__name__}: {str(exc)[:150]})")

    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())