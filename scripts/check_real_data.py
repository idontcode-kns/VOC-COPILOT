"""Show what real (non-demo) feedback is in the database. Read-only; prints no secrets.

Usage (repo root, venv active):
    python scripts\\check_real_data.py
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

import psycopg  # noqa: E402

from app.config import get_settings  # noqa: E402


def main() -> int:
    url = get_settings().psycopg_url
    if not url:
        print("FAIL: DATABASE_URL is not set.")
        return 1
    with psycopg.connect(url, connect_timeout=20) as conn:
        total = conn.execute("select count(*) from reviews where is_demo = false").fetchone()[0]
        print(f"Real (non-demo) reviews: {total}")
        if total == 0:
            print("None stored. Rerun the ingest commands and send me their JSON output.")
            return 0

        print("\nBy source and sentiment:")
        for source, sentiment, count in conn.execute(
            "select source, coalesce(sentiment, 'none'), count(*) from reviews "
            "where is_demo = false group by 1, 2 order by 1, 2"
        ):
            print(f"  {source:<14} {sentiment:<10} {count}")

        missing = conn.execute(
            "select count(*) from reviews where is_demo = false and embedding is null"
        ).fetchone()[0]
        print(f"\nReal reviews without an embedding: {missing}")

        print("\nMost recent real reviews:")
        for source, published, title, text in conn.execute(
            "select source, published_at, coalesce(title, ''), text from reviews "
            "where is_demo = false order by published_at desc nulls last limit 5"
        ):
            line = (title or text).replace("\n", " ")[:90]
            print(f"  [{source}] {published.date() if published else '-'}  {line}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())