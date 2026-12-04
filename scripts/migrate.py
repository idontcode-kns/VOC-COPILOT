"""Apply SQL migrations in backend/migrations to the database in DATABASE_URL.

Usage (from repo root, with the backend venv active):
    python scripts\\migrate.py

Applied migrations are recorded in the schema_migrations table, so re-running is safe.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

import psycopg  # noqa: E402

from app.config import get_settings  # noqa: E402


def main() -> int:
    settings = get_settings()
    url = settings.psycopg_url
    if not url:
        print("FAIL: DATABASE_URL is not set. Add it to .env first.")
        return 1

    files = sorted((ROOT / "backend" / "migrations").glob("*.sql"))
    if not files:
        print("FAIL: no migration files found in backend/migrations")
        return 1

    try:
        with psycopg.connect(url, autocommit=True, connect_timeout=15) as conn:
            conn.execute(
                "create table if not exists schema_migrations ("
                "version text primary key, applied_at timestamptz not null default now())"
            )
            conn.execute("alter table schema_migrations enable row level security")
            applied = {r[0] for r in conn.execute("select version from schema_migrations")}

            for path in files:
                if path.name in applied:
                    print(f"SKIP  {path.name} (already applied)")
                    continue
                print(f"APPLY {path.name} ...")
                with conn.transaction():
                    conn.execute(path.read_text(encoding="utf-8"))
                    conn.execute(
                        "insert into schema_migrations (version) values (%s)", (path.name,)
                    )
                print(f"DONE  {path.name}")
    except psycopg.Error as exc:
        print(f"FAIL: database error: {type(exc).__name__}: {exc}")
        return 1

    print("PASS: migrations complete")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())