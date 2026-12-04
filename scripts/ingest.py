"""Run one connector end to end.

Usage (repo root, venv active):
    python scripts\\ingest.py --source local
    python scripts\\ingest.py --source local --path data\\sample_import.csv
    python scripts\\ingest.py --source github --limit 50
    python scripts\\ingest.py --source youtube          (needs YOUTUBE_API_KEY)

A source with missing credentials is reported as "disabled" and exits 0; only a real
failure exits 1. After inserting, it embeds new rows, recomputes duplicates, and refreshes problems.
"""

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
sys.path.insert(0, str(ROOT / "scripts"))

from sqlalchemy import func, select  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from app.config import get_settings  # noqa: E402
from app.db.session import get_engine  # noqa: E402
from app.ingestion.registry import get_adapter  # noqa: E402
from app.models.ingestion import IngestionRun  # noqa: E402
from app.models.review import Review  # noqa: E402
from app.services.ingest_pipeline import run_adapter  # noqa: E402
from seed import (  # noqa: E402
    embed_missing_reviews,
    get_or_create_product,
    rebuild_problems,
    run_dedup,
    upsert_sources,
    upsert_themes,
)

SOURCE_CHOICES = ["local", "google_play", "youtube", "reddit", "github", "web"]


def main() -> int:
    parser = argparse.ArgumentParser(description="Run a Copilot Pulse ingestion connector.")
    parser.add_argument("--source", required=True, choices=SOURCE_CHOICES)
    parser.add_argument("--limit", type=int, default=None, help="max records (default 100; local: all)")
    parser.add_argument("--path", default=None, help="file path for --source local (CSV or JSON)")
    parser.add_argument("--skip-analysis", action="store_true", help="skip embed/dedup/problems")
    args = parser.parse_args()

    if not get_settings().sqlalchemy_url:
        print("FAIL: DATABASE_URL is not set.")
        return 1
    engine = get_engine()
    if engine is None:
        print("FAIL: could not create database engine.")
        return 1

    limit = args.limit or (100000 if args.source == "local" else 100)
    adapter = get_adapter(args.source, path=args.path)

    with Session(engine) as session:
        product = get_or_create_product(session)
        upsert_sources(session)
        theme_ids = upsert_themes(session, product.id)
        session.commit()

        result = run_adapter(session, product, adapter, limit, theme_ids)
        print(json.dumps({k: v for k, v in result.items() if k != "run_id"}, indent=2))

        if result["status"] in ("disabled", "failed"):
            return 0 if result["status"] == "disabled" else 1

        if result["records_collected"] > 0 and not args.skip_analysis:
            try:
                embedded = embed_missing_reviews(session, product.id)
                session.commit()
                print(f"PASS: {embedded} reviews embedded")
            except Exception as exc:  # embedding failure must not damage stored data
                session.rollback()
                print(f"WARN: embedding step failed ({type(exc).__name__}); rows are saved, run backfill.py later")

            try:
                exact, semantic = run_dedup(session, product.id)
                session.commit()
                run = session.get(IngestionRun, result["run_id"])
                if run is not None:
                    run.duplicates = session.scalar(
                        select(func.count(Review.id)).where(
                            Review.product_id == product.id,
                            Review.is_duplicate.is_(True),
                            Review.collected_at >= run.started_at,
                        )
                    ) or 0
                    session.commit()
                print(f"PASS: dedup found {exact} exact + {semantic} semantic duplicates in the dataset")
                problems = rebuild_problems(session, product.id, theme_ids)
                session.commit()
                print(f"PASS: {problems} problems refreshed")
            except Exception as exc:
                session.rollback()
                print(f"WARN: analysis step failed ({type(exc).__name__}); data is saved")

    return 0 if result["status"] in ("success", "partial") else 1


if __name__ == "__main__":
    raise SystemExit(main())