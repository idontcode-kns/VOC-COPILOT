"""Compare every SQLAlchemy model's columns against the real database tables.

Usage (repo root, venv active):
    python scripts\\check_schema.py

A model column that does not exist in the database breaks INSERTs, so those are FAIL.
Database columns the model does not map are only listed as INFO (e.g. search_tsv).
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from sqlalchemy import text  # noqa: E402

from app.db.session import get_engine  # noqa: E402
from app.models import Product  # noqa: E402


def main() -> int:
    engine = get_engine()
    if engine is None:
        print("FAIL: DATABASE_URL is not set.")
        return 1

    with engine.connect() as conn:
        rows = conn.execute(
            text(
                "select table_name, column_name from information_schema.columns "
                "where table_schema = 'public'"
            )
        ).all()

    db_cols: dict[str, set[str]] = {}
    for table_name, column_name in rows:
        db_cols.setdefault(table_name, set()).add(column_name)

    failures = 0
    for name, table in sorted(Product.metadata.tables.items()):
        model_cols = {c.name for c in table.columns}
        actual = db_cols.get(name)
        if actual is None:
            print(f"FAIL  {name}: table does not exist in the database")
            failures += 1
            continue
        extra = sorted(model_cols - actual)
        unmapped = sorted(actual - model_cols)
        if extra:
            print(f"FAIL  {name}: model has columns missing in DB: {', '.join(extra)}")
            failures += 1
        else:
            note = f" (unmapped DB columns: {', '.join(unmapped)})" if unmapped else ""
            print(f"PASS  {name}{note}")

    print("PASS: models match the database" if not failures else f"FAIL: {failures} table(s) mismatched")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())