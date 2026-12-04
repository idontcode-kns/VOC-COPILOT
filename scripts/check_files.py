"""Offline project check (no database needed): files exist, compile, contain the fixed code,
and the app imports. Run after pasting a batch of files.

Usage (repo root, venv active):
    python scripts\\check_files.py
"""

import py_compile
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

LAYOUT = {
    "backend/app": ["__init__", "config", "main"],
    "backend/app/api": [
        "__init__", "deps", "health", "products", "reviews", "themes", "problems",
        "events", "analytics", "search", "ingestion", "copilot", "sources", "explore",
    ],
    "backend/app/db": ["__init__", "base", "session"],
    "backend/app/models": [
        "__init__", "product", "theme", "problem", "review", "event", "insight", "ingestion",
    ],
    "backend/app/schemas": [
        "__init__", "common", "review", "problem", "theme", "product", "event",
        "analytics", "search", "copilot", "ingestion",
    ],
    "backend/app/services": [
        "__init__", "text_normalize", "embeddings", "dedup", "evidence", "enrich",
        "ingest_pipeline", "search",
    ],
    "backend/app/ingestion": [
        "__init__", "base", "local", "google_play", "youtube", "reddit", "github", "web", "registry",
    ],
    "backend/app/ai": ["__init__", "gemini", "classifier"],
    "backend/app/agents": ["__init__", "tools", "graph"],
    "backend/app/utils": ["__init__", "logging"],
    "backend/tests": [
        "test_health", "test_models", "test_db", "test_normalization", "test_dedup",
        "test_evidence", "test_api_integration", "test_enrich", "test_adapters",
        "test_classifier", "test_agent",
    ],
    "scripts": [
        "migrate", "generate_demo_data", "seed", "ingest", "backfill", "check_schema",
        "analyze", "test_gemini", "check_files",
    ],
}
OTHER_FILES = [
    ".env", ".env.example", ".gitignore", "backend/requirements.txt", "backend/pyproject.toml",
    "backend/migrations/001_init.sql", "data/demo_reviews.csv", "data/demo_events.csv",
    "data/sample_import.csv",
]
FRONTEND_FILES = [
    "package.json", "next.config.mjs", "tsconfig.json", "tailwind.config.ts",
    "postcss.config.mjs", ".eslintrc.json", ".prettierrc", ".env.example",
    "app/globals.css", "app/layout.tsx", "app/providers.tsx", "app/page.tsx",
    "app/dashboard/page.tsx", "app/products/page.tsx", "app/products/[id]/page.tsx",
    "app/reviews/page.tsx", "app/themes/page.tsx", "app/problems/page.tsx",
    "app/sources/page.tsx", "app/events/page.tsx", "app/evidence/page.tsx",
    "app/copilot/page.tsx", "app/settings/page.tsx",
    "components/Shell.tsx", "components/ui.tsx", "components/charts.tsx",
    "components/ReviewCard.tsx", "components/Pagination.tsx", "components/ProductGate.tsx",
    "components/ProblemPanel.tsx", "components/ThemePanel.tsx",
    "components/EventComparison.tsx",
    "lib/api.ts", "lib/format.ts", "hooks/useApi.ts", "hooks/useProduct.tsx",
    "hooks/useTheme.tsx", "types/api.ts",
]
MARKERS = {
    "backend/requirements.txt": ["sentence-transformers", "langgraph", "httpx2"],
    "backend/app/db/session.py": ["statement_timeout", "keepalives"],
    "backend/app/models/review.py": ["sa_text"],
    "backend/app/services/dedup.py": ["_clamp_similarity"],
    "scripts/seed.py": ["INSERT_CHUNK", "is_distinct_from"],
    "backend/app/api/copilot.py": ["run_copilot"],
    "backend/app/api/events.py": ["compare_event"],
    "backend/app/main.py": ["explore_router", "filters_router"],
    "frontend/package.json": ['"next": "^14.2.35"'],
}


def main() -> int:
    failures = 0

    def fail(message: str) -> None:
        nonlocal failures
        failures += 1
        print(f"FAIL  {message}")

    for folder, names in LAYOUT.items():
        for name in names:
            rel = f"{folder}/{name}.py"
            path = ROOT / rel
            if not path.exists():
                fail(f"missing file: {rel}")
                continue
            try:
                py_compile.compile(str(path), doraise=True)
            except py_compile.PyCompileError as exc:
                fail(f"syntax error in {rel}: {exc.msg.strip().splitlines()[-1]}")
    for rel in OTHER_FILES:
        if not (ROOT / rel).exists():
            fail(f"missing file: {rel}")
    for rel in FRONTEND_FILES:
        if not (ROOT / "frontend" / rel).exists():
            fail(f"missing file: frontend/{rel}")
    for rel, needles in MARKERS.items():
        path = ROOT / rel
        if not path.exists():
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        for needle in needles:
            if needle not in text:
                fail(f"{rel} looks outdated (expected to contain '{needle}')")

    sys.path.insert(0, str(ROOT / "backend"))
    try:
        import app.main  # noqa: F401
    except Exception as exc:
        fail(f"app failed to import: {type(exc).__name__}: {exc}")

    if failures:
        print(f"FAIL: {failures} problem(s) found")
        return 1
    print("PASS: all files present, compiled, up to date, and the app imports")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
