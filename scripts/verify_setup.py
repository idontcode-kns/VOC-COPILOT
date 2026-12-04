"""Check the whole setup and report PASS / WARNING / FAIL for each item.

Usage (repo root, venv active):
    python scripts\\verify_setup.py
    python scripts\\verify_setup.py --backend-url https://your-service.onrender.com

Never prints secrets. Exits 1 if anything FAILS (warnings do not fail the run).
"""

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

COUNTS = {"PASS": 0, "WARNING": 0, "FAIL": 0}


def report(level: str, name: str, detail: str = "") -> None:
    COUNTS[level] += 1
    print(f"{level:<8}{name}" + (f"  ({detail})" if detail else ""))


def section(title: str) -> None:
    print(f"\n--- {title} ---")


def check_python() -> None:
    v = sys.version_info
    version = f"{v.major}.{v.minor}.{v.micro}"
    if (v.major, v.minor) in ((3, 11), (3, 12)):
        report("PASS", "Python version", version)
    elif (v.major, v.minor) >= (3, 13):
        report("WARNING", "Python version", f"{version}: ML packages may fail on 3.13+, use 3.12")
    else:
        report("FAIL", "Python version", f"{version}: need 3.11 or 3.12")


def check_node() -> None:
    node = shutil.which("node")
    if not node:
        report("WARNING", "Node.js", "not found on PATH (needed for the frontend)")
    else:
        try:
            out = subprocess.run([node, "--version"], capture_output=True, text=True, timeout=10)
            text = out.stdout.strip()
            major = int(text.lstrip("v").split(".")[0])
            if major < 18:
                report("FAIL", "Node.js", f"{text}: need 18.18 or newer (22 LTS recommended)")
            elif major == 18:
                report("WARNING", "Node.js", f"{text}: works but is end-of-life, use 22 LTS")
            else:
                report("PASS", "Node.js", text)
        except Exception as exc:
            report("WARNING", "Node.js", f"could not read version ({type(exc).__name__})")
    report("PASS" if shutil.which("npm") else "WARNING", "npm", "found" if shutil.which("npm") else "not found")


def load_settings():  # type: ignore[no-untyped-def]
    env_file = ROOT / ".env"
    if env_file.exists():
        report("PASS", ".env file", "found")
    else:
        report("FAIL", ".env file", "missing: copy .env.example to .env")
    try:
        from app.config import get_settings

        settings = get_settings()
        return settings
    except Exception as exc:
        report("FAIL", "Settings", f"could not load .env ({type(exc).__name__}): check for empty numeric values")
        return None


def check_env(settings) -> None:  # type: ignore[no-untyped-def]
    try:
        url = settings.psycopg_url
    except ValueError:
        report("FAIL", "DATABASE_URL", "must start with postgresql:// or postgres://")
        return
    if url:
        report("PASS", "DATABASE_URL", "set")
    else:
        report("FAIL", "DATABASE_URL", "not set in .env")
    if settings.gemini_configured:
        report("PASS", "GEMINI_API_KEY", f"set, model {settings.gemini_model} (test: scripts\\test_gemini.py)")
    else:
        report("WARNING", "GEMINI_API_KEY", "not set: the copilot will return a database readout (optional)")
    connectors = {
        "YouTube": bool(settings.youtube_api_key),
        "Reddit": bool(settings.reddit_client_id and settings.reddit_client_secret),
        "GitHub token": bool(settings.github_token),
    }
    on = [name for name, ok in connectors.items() if ok]
    report("PASS", "Optional connectors", ", ".join(on) if on else "none configured (demo and local data still work)")


def check_database(settings) -> None:  # type: ignore[no-untyped-def]
    try:
        url = settings.psycopg_url
    except ValueError:
        return
    if not url:
        return
    try:
        import psycopg

        import app.models  # noqa: F401
        from app.db.base import Base

        with psycopg.connect(url, connect_timeout=15) as conn:
            conn.execute("select 1")
            report("PASS", "Database connection", "connected")

            has_vector = conn.execute(
                "select exists(select 1 from pg_extension where extname = 'vector')"
            ).fetchone()
            if has_vector and has_vector[0]:
                report("PASS", "pgvector extension", "installed")
            else:
                report("FAIL", "pgvector extension", "missing: run python scripts\\migrate.py")

            present = {
                r[0]
                for r in conn.execute("select tablename from pg_tables where schemaname = 'public'")
            }
            missing = sorted(set(Base.metadata.tables) - present)
            if missing:
                report("FAIL", "Database tables", f"missing {', '.join(missing)}: run python scripts\\migrate.py")
                return
            report("PASS", "Database tables", f"all {len(Base.metadata.tables)} present")

            dim = conn.execute(
                "select a.atttypmod from pg_attribute a "
                "join pg_class c on c.oid = a.attrelid "
                "join pg_namespace n on n.oid = c.relnamespace "
                "where n.nspname = 'public' and c.relname = 'reviews' and a.attname = 'embedding'"
            ).fetchone()
            if dim and dim[0] == settings.embedding_dim:
                report("PASS", "Vector dimension", str(dim[0]))
            else:
                report("FAIL", "Vector dimension", f"database {dim[0] if dim else '?'} vs EMBEDDING_DIM {settings.embedding_dim}")

            row = conn.execute(
                "select (select count(*) from reviews), "
                "(select count(*) from reviews where embedding is null), "
                "(select count(*) from problems), (select count(*) from product_events)"
            ).fetchone()
            reviews, unembedded, problems, events = row if row else (0, 0, 0, 0)
            if reviews == 0:
                report("WARNING", "Data", "no reviews yet: run python scripts\\seed.py")
            else:
                report("PASS", "Data", f"{reviews} reviews, {problems} problems, {events} events")
                if unembedded:
                    report("WARNING", "Embeddings", f"{unembedded} reviews lack embeddings: run python scripts\\backfill.py --only embedding")
                else:
                    report("PASS", "Embeddings", "all reviews embedded")
    except Exception as exc:
        report("FAIL", "Database connection", f"{type(exc).__name__}: check DATABASE_URL, network/VPN, and that the Supabase project is not paused")


def check_backend(url: str) -> None:
    try:
        import httpx

        live = httpx.get(f"{url}/health/live", timeout=10)
        if live.status_code != 200:
            report("WARNING", "Backend health", f"{url} answered HTTP {live.status_code}")
            return
        health = httpx.get(f"{url}/health", timeout=20).json()
        if health.get("status") == "ok":
            report("PASS", "Backend health", f"{url} is ok (v{health.get('version')})")
        else:
            report("WARNING", "Backend health", f"{url} is up but status is '{health.get('status')}'")
    except Exception as exc:
        report("WARNING", "Backend health", f"{url} not reachable ({type(exc).__name__}): start the backend, then rerun")


def check_embedding_model(settings) -> None:  # type: ignore[no-untyped-def]
    try:
        from huggingface_hub import try_to_load_from_cache
    except ImportError:
        report("WARNING", "Embedding model", "sentence-transformers not installed (needed to seed/ingest locally)")
        return
    cached = try_to_load_from_cache(settings.embedding_model, "config.json")
    if isinstance(cached, str):
        report("PASS", "Embedding model", f"{settings.embedding_model} is downloaded")
    else:
        report("WARNING", "Embedding model", "not downloaded yet: the first seed run downloads about 90 MB")


def check_frontend() -> None:
    frontend = ROOT / "frontend"
    if not (frontend / "package.json").exists():
        report("FAIL", "Frontend", "frontend/package.json missing")
        return
    report("PASS", "Frontend project", "package.json found")
    if (frontend / "node_modules").exists():
        report("PASS", "Frontend packages", "installed")
    else:
        report("WARNING", "Frontend packages", "not installed: cd frontend; npm install")
    env_local = frontend / ".env.local"
    if env_local.exists() and "NEXT_PUBLIC_API_URL=" in env_local.read_text(encoding="utf-8", errors="replace"):
        report("PASS", "Frontend API URL", "frontend/.env.local sets NEXT_PUBLIC_API_URL")
    else:
        report("WARNING", "Frontend API URL", "create frontend/.env.local with NEXT_PUBLIC_API_URL=http://localhost:8000")


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify the Copilot Pulse setup.")
    parser.add_argument("--backend-url", default="http://localhost:8000")
    args = parser.parse_args()

    section("Tools")
    check_python()
    check_node()
    section("Configuration")
    settings = load_settings()
    if settings is not None:
        check_env(settings)
        section("Database")
        check_database(settings)
        section("Models")
        check_embedding_model(settings)
    section("Services")
    check_backend(args.backend_url.rstrip("/"))
    section("Frontend")
    check_frontend()

    print(f"\nSummary: {COUNTS['PASS']} PASS, {COUNTS['WARNING']} WARNING, {COUNTS['FAIL']} FAIL")
    return 1 if COUNTS["FAIL"] else 0


if __name__ == "__main__":
    raise SystemExit(main())