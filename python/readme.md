# Copilot Pulse — Evidence-Backed Voice of Customer Intelligence

Copilot Pulse collects customer feedback about a product (the demo product is **Microsoft Copilot**),
classifies and clusters it, detects emerging problems, and shows the evidence behind every insight,
down to the original source link when one exists.

> **All demo data is synthetic.** The reviews and events seeded by default are generated for
> demonstration. They are labeled `is_demo` in the database and flagged in the UI. They are not real
> customer feedback or real product announcements.

## Why this project exists

Product teams drown in feedback scattered across app stores, forums, video comments and issue
trackers. Dashboards that only show sentiment score don't tell a PM what to investigate or whether
to believe it. This project demonstrates a different shape of tool: one where **every AI insight can
be traced back to real evidence**, and where the system is honest about what it does not know.

## The product problem

| Question a PM asks | Where Copilot Pulse answers it |
|---|---|
| What are customers experiencing? | Dashboard, Feedback explorer |
| What problems are appearing, and which are growing? | Problem radar |
| Where is the evidence, and from which sources? | Evidence explorer |
| Is this isolated or across several sources? | Source intelligence, evidence strength |
| What changed around the same time? | Product events (before/after comparison, never causal) |
| What should I investigate next? | Copilot (answers from tool results only) |

## Target users

Product managers, product marketing managers, UX researchers, and customer-insight teams who need
to move from "customers are unhappy" to "here is the specific problem, how strong the evidence is,
and where to look next".

## Core principle

**Insight → Evidence → Diagnosis → Decision → Verification.** An insight links to a problem, which
links to supporting reviews, which link to their source and original URL. URLs are never invented.

## Workflow

COLLECT → NORMALIZE → VALIDATE → DEDUPLICATE → CLASSIFY → EMBED → CLUSTER → DETECT →
INVESTIGATE → GENERATE INSIGHT → SHOW EVIDENCE → PM DECISION → VERIFY

Cost control: bulk work is local and rule-based (cleaning, hashing, duplicate detection, rule-based
sentiment/theme/severity, local embeddings, clustering). The LLM (Gemini) is used only to name
problem clusters, classify hard cases, and summarize retrieved evidence for the copilot.

## Architecture

```mermaid
flowchart LR
  subgraph Sources
    L[Local CSV/JSON] --- Y[YouTube API] --- R[Reddit API] --- G[GitHub API] --- W[Web, robots-aware] --- P[Google Play, opt-in]
  end
  Sources --> I[Ingestion pipeline: validate, normalize, dedupe, classify]
  I --> DB[(Supabase Postgres + pgvector)]
  I --> E[Local embeddings: MiniLM, 384 dims]
  E --> DB
  DB --> A[Analytics + problem detection + evidence strength]
  DB --> API[FastAPI]
  A --> API
  API --> C[LangGraph copilot: planner, tools, synthesizer]
  C -->|summaries only| GM[Gemini free tier, optional]
  API --> FE[Next.js dashboard on Vercel]
```

**Evidence strength vs AI confidence.** *AI confidence* is how sure a model was about one label.
*Evidence strength* is how much to trust that a *pattern* is real, computed from volume, source
diversity, recency, sentiment agreement and time span. They are stored and shown separately.

## Tech stack

| Layer | Choice |
|---|---|
| Frontend | Next.js 14 (App Router), TypeScript, Tailwind CSS, Recharts, TanStack Query |
| Backend | Python 3.12, FastAPI, Pydantic, SQLAlchemy 2 |
| Database | Supabase PostgreSQL + pgvector (HNSW index, cosine distance) |
| Embeddings | SentenceTransformers `all-MiniLM-L6-v2` (384 dims), CPU or CUDA |
| NLP | Rule-based sentiment/theme/severity, scikit-learn clustering |
| LLM | Gemini API (optional, free quota) |
| Agent | LangGraph |
| Observability | Structured logs, `/health` metrics, optional Logfire |
| Hosting | Vercel (frontend), Render Free (backend), Supabase Free (database) |
| Automation | GitHub Actions |

Docker is intentionally not included: it would be untested here, and Render runs the Python app natively.

## Repository layout

```
voc-copilot/
├── README.md  LICENSE  .gitignore  .env.example  render.yaml
├── .github/workflows/        ci.yml, ingestion.yml
├── backend/
│   ├── requirements.txt          full set (local, GitHub Actions)
│   ├── requirements-api.txt      deployed API set (Render, CI)
│   ├── pyproject.toml
│   ├── migrations/001_init.sql
│   ├── app/  api/ db/ models/ schemas/ services/ ingestion/ ai/ agents/ utils/
│   └── tests/
├── frontend/                 Next.js app (app/, components/, hooks/, lib/, types/)
├── scripts/                  migrate, generate_demo_data, seed, ingest, backfill, analyze,
│                             check_schema, check_files, test_gemini, verify_setup
└── data/                     demo_reviews.csv, demo_events.csv, sample_import.csv
```

## Prerequisites (Windows 10/11, PowerShell)

| Tool | Version | Check |
|---|---|---|
| Python | 3.12 (3.11 works; avoid 3.13 for ML packages) | `py -3.12 --version` |
| Node.js | 22 LTS recommended (18.18+ works) | `node --version` |
| Git | any recent | `git --version` |
| VS Code | optional | |

Free accounts: GitHub, Supabase, Vercel, Render. Gemini (Google AI Studio) is optional.

## Local setup

All commands run from the repository root in PowerShell unless noted.

```powershell
# 1. Python environment (one virtual environment at the repo root)
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r backend\requirements.txt

# 2. Settings
Copy-Item .env.example .env        # then edit .env (see Supabase setup)

# 3. Frontend packages
cd frontend
npm install
Set-Content .env.local "NEXT_PUBLIC_API_URL=http://localhost:8000"
cd ..
```

If PowerShell blocks the activate script: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.
Always install with `python -m pip` so packages go into the active environment.

### Supabase setup

1. Create a project at https://supabase.com (Free plan). Save the generated database password.
2. Click **Connect** at the top of the project and copy the **Session pooler** URI. It works over
   IPv4; the direct connection often does not.
3. Replace `[YOUR-PASSWORD]` (and remove the brackets) and put the result in `.env` as
   `DATABASE_URL=...` with no quotes.
4. You do not enable pgvector by hand: the migration runs `create extension if not exists vector`.

Keys: this project uses **only the connection string**. The Supabase URL, anon key and service-role
key are not used anywhere. Never put a service-role key in frontend code. Row Level Security is
enabled with no policies, so the public REST API exposes nothing.

### Gemini setup (optional)

1. Create a key in Google AI Studio (https://aistudio.google.com/apikey). Billing is not required.
2. Put it in `.env` as `GEMINI_API_KEY=...`.
3. Run `python scripts\test_gemini.py`. If it fails, it lists the Flash models your key can call;
   put one in `GEMINI_MODEL`. Model names and free quotas change, so check AI Studio.
4. Free-tier prompts may be used by Google to improve its products, so never send private data.
   The demo data is synthetic.

Without a key, everything works. The copilot returns a direct database readout instead of an AI summary.

### Environment variables

Defined in `.env.example` (backend) and `frontend/.env.example` (frontend).

| Variable | Needed | Purpose |
|---|---|---|
| `DATABASE_URL` | **Required** | Supabase Session pooler connection string |
| `CORS_ORIGINS` | Production | Browser origins allowed to call the API (your Vercel URL) |
| `SEMANTIC_SEARCH_ENABLED` | Production | `false` on Render free (512 MB) |
| `APP_ENV`, `LOG_LEVEL`, `LOG_JSON` | Optional | Logging and environment name |
| `RATE_LIMIT_PER_MINUTE`, `COPILOT_RATE_LIMIT_PER_MINUTE`, `MAX_REQUEST_BODY_BYTES` | Optional | In-process protection |
| `EMBEDDING_MODEL`, `EMBEDDING_DIM`, `EMBEDDING_DEVICE`, `EMBEDDING_BATCH_SIZE` | Optional | Local embeddings (dimension must match the database) |
| `GEMINI_API_KEY`, `GEMINI_MODEL` | Optional | LLM features |
| `YOUTUBE_API_KEY`, `REDDIT_CLIENT_ID`, `REDDIT_CLIENT_SECRET`, `REDDIT_USER_AGENT`, `GITHUB_TOKEN`, `GITHUB_REPO`, `ENABLE_GOOGLE_PLAY`, `WEB_SOURCE_URLS` | Optional | Connectors; each is disabled when unconfigured |
| `LOGFIRE_TOKEN` | Optional | Needs `pip install "logfire[fastapi]"` |
| `NEXT_PUBLIC_API_URL` | Frontend | Backend base URL (set in Vercel for production) |

### Database, seed data, and running

```powershell
python scripts\migrate.py                 # create tables, indexes, pgvector (safe to rerun)
python scripts\generate_demo_data.py      # writes data\demo_reviews.csv and demo_events.csv
python scripts\seed.py                    # loads demo data, embeddings, duplicates, problems (idempotent)
python scripts\check_schema.py            # models match the database
python scripts\verify_setup.py            # PASS / WARNING / FAIL report for the whole setup
```

Run the backend (http://localhost:8000, API docs at `/docs`):

```powershell
cd backend
uvicorn app.main:app --reload --port 8000
```

Run the frontend in a second terminal (http://localhost:3000):

```powershell
cd frontend
npm run dev
```

### Tests

```powershell
cd backend
python -m pytest                 # database tests skip themselves when no database is configured
python -m pytest --runslow       # also runs tests that load the embedding model
cd ..\frontend
npm run typecheck
npm run lint
```

### Ingestion, analysis, backfill

```powershell
python scripts\ingest.py --source local --path data\sample_import.csv
python scripts\ingest.py --source github --limit 50
python scripts\ingest.py --source youtube          # disabled cleanly without YOUTUBE_API_KEY
python scripts\analyze.py                          # name problems in real (non-demo) reviews
python scripts\backfill.py                         # fill missing sentiment, theme, embeddings, metadata
```

Connector status (`SUPPORTED_DIRECTLY`, `SUPPORTED_WITH_USER_API_KEY`, `SUPPORTED_WITH_AUTHORIZATION`,
`OPTIONAL`, `DEMO_ONLY`) is shown on the Sources and Settings pages. Missing credentials return
`status: disabled` and never crash anything.

## API overview

`GET /health`, `/health/live`, `/api/products[/{id}]`, `/api/reviews[/{id}]`, `/api/themes[/{id}]`,
`/api/problems[/{id}]`, `/api/events`, `/api/events/{id}/comparison`, `/api/analytics/{overview,trends,sources,sentiment,themes,problems}`,
`/api/search`, `/api/sources`, `/api/sources/{name}/detail`, `/api/filters`, `/api/explore/{theme,problem}/{id}`,
`POST /api/ingestion/run`, `POST /api/copilot/chat`. Interactive docs: `/docs`.

## Deployment

Order: **Supabase (done) → Render (backend) → Vercel (frontend) → set CORS → GitHub Actions.**

### Push to GitHub

```powershell
git init
git add .
git status                      # confirm .env is NOT listed
git commit -m "Initial commit"
git branch -M main
git remote add origin https://github.com/<you>/<repo>.git
git push -u origin main
git ls-files | Select-String "\.env$"      # must print nothing
```

Commit `frontend\package-lock.json` (CI and Vercel use it).

### Backend on Render (free)

1. Render dashboard → **New + → Web Service** → connect the GitHub repo.
2. Settings: **Root Directory** `backend` · **Runtime** Python · **Build Command**
   `pip install --upgrade pip && pip install -r requirements-api.txt` · **Start Command**
   `uvicorn app.main:app --host 0.0.0.0 --port $PORT` · **Instance type** Free ·
   **Health Check Path** `/health/live`.
3. Environment variables: `PYTHON_VERSION=3.12.8`, `DATABASE_URL`, `APP_ENV=production`,
   `LOG_JSON=true`, `SEMANTIC_SEARCH_ENABLED=false`, `CORS_ORIGINS` (set after the Vercel step),
   optional `GEMINI_API_KEY`.
4. Deploy. When live, open `https://<service>.onrender.com/health`.

Or use the `render.yaml` Blueprint in this repo. Free web services have 512 MB RAM, spin down after
15 minutes idle, and take about a minute to wake. Render's free tier has not required a card at
signup in the sources I checked; if the signup flow asks for one, that policy has changed.

### Frontend on Vercel (free)

1. Vercel → **Add New → Project** → import the repo.
2. **Root Directory**: `frontend`. Framework: Next.js (auto-detected). Build command: default `next build`.
3. Environment variable: `NEXT_PUBLIC_API_URL=https://<service>.onrender.com` (no trailing slash).
   It is baked in at build time, so redeploy after changing it.
4. Deploy, then open the Vercel URL and confirm the dashboard loads.
5. Back on Render, set `CORS_ORIGINS=https://<your-app>.vercel.app` (comma-separate extra origins;
   preview deployments have different URLs) and redeploy the backend.

Vercel's Hobby plan is for personal, non-commercial use.

### GitHub Actions

- **CI** (`ci.yml`): runs on every push and pull request: backend lint and tests with the same
  dependencies Render installs, plus frontend lint, type check and build. No secrets needed.
- **Ingestion** (`ingestion.yml`): runs every 6 hours *only if* you set the repository variable
  `ENABLE_SCHEDULED_INGESTION` to `true`. Manual runs always work.

Setup: repo → **Settings → Secrets and variables → Actions**.
Secrets: `DATABASE_URL` (required for ingestion), optional `GEMINI_API_KEY`, `YOUTUBE_API_KEY`,
`REDDIT_CLIENT_ID`, `REDDIT_CLIENT_SECRET`. Variables: `ENABLE_SCHEDULED_INGESTION`, optional
`PULSE_GITHUB_REPO` (the repo whose issues to ingest; variable names cannot start with `GITHUB_`).

Run manually: **Actions → Ingestion → Run workflow**, pick a source. Logs: open the run, then the
"Run ingestion" step. To save quota: keep the schedule off unless you want it, keep the limit low,
and remember each scheduled run installs dependencies (cached after the first run).
GitHub-hosted runners are free for public repositories; private repositories have a monthly free
allowance, so check your plan at github.com/settings/billing.

### Production smoke test

```powershell
Invoke-RestMethod https://<service>.onrender.com/health/live          # {"status":"alive"}
Invoke-RestMethod https://<service>.onrender.com/health               # database.connected = True
Invoke-RestMethod "https://<service>.onrender.com/api/analytics/overview?product=microsoft-copilot"
Invoke-RestMethod -Method Post -ContentType "application/json" -Body '{"message":"What are the biggest complaints?"}' https://<service>.onrender.com/api/copilot/chat
```

The first request after idle can take up to a minute. Then open the Vercel URL and check
Dashboard, Feedback (try a search), Problems, Evidence, Events, Sources, Copilot, Settings.

## Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| `ModuleNotFoundError` | Packages not installed in the active environment, or wrong folder | Activate the venv, then `python -m pip install -r backend\requirements.txt`. Run scripts from the repo root |
| `pip install` fails (torch) | Large download or wheel mismatch | `python -m pip install torch --index-url https://download.pytorch.org/whl/cpu`, then the requirements install again |
| `npm install` fails | Node too old or network | Use Node 22 LTS, delete `frontend\node_modules`, rerun `npm install` |
| Node version error | Node below 18.18 | Install Node 22 LTS, reopen PowerShell |
| Python version error | 3.13 breaks some ML wheels | `py -3.12 -m venv .venv` |
| CORS error in browser | `CORS_ORIGINS` missing the frontend URL | Set it on Render to `https://<app>.vercel.app`, redeploy |
| 404 on an API call | Wrong path or `NEXT_PUBLIC_API_URL` wrong | Compare with `/docs`; check the variable has no trailing slash |
| 429 | Rate limit hit | Wait for `Retry-After` seconds; raise `RATE_LIMIT_PER_MINUTE` if needed |
| 500 | Backend exception | Check Render logs; the response includes a `request_id` to search for |
| 503 "Database is not configured" | `DATABASE_URL` not set where the backend runs | Set it in `.env` (local) or Render env vars |
| Supabase connection failure | Paused project, direct (IPv6) URL, VPN, or wrong password | Restore the project in the dashboard, use the Session pooler URI, turn off VPN, reset the password if needed |
| `SSL SYSCALL error: EOF` | Network dropped the connection mid-query | Rerun (scripts are resumable); try another network |
| `statement timeout` | Free-tier database is slow on big writes | Rerun; keepalives and a 300 s timeout are already set in `backend\app\db\session.py` |
| pgvector missing / dimension mismatch | Migration not applied or model dimension changed | `python scripts\migrate.py`; keep `EMBEDDING_DIM=384` with the default model |
| Gemini HTTP 404 or quota 0 | Model retired or not on your free tier | `python scripts\test_gemini.py` lists usable models; set `GEMINI_MODEL` |
| Gemini invalid key (HTTP 400/403) | Wrong or unrestricted key | Recreate the key in AI Studio, update `.env`, rerun the test script |
| Embedding model failure | Download blocked or interrupted | Rerun the seed on a stable network; delete `%USERPROFILE%\.cache\huggingface` and retry |
| Render deploy fails | Wrong root directory or build command | Root `backend`, build `pip install -r requirements-api.txt`, start with `$PORT` |
| Render out of memory | Embeddings loaded on 512 MB | Keep `SEMANTIC_SEARCH_ENABLED=false` and `requirements-api.txt` |
| Vercel build fails | Missing lockfile, type error, or wrong root | Root `frontend`; run `npm run typecheck` and `npm run build` locally first |
| GitHub Actions fails | Missing secret or failing test | Read the failing step; for ingestion add the `DATABASE_URL` secret |
| Environment variable missing | `.env` not in the repo root, or value empty | `python scripts\verify_setup.py` shows what is missing |
| Migration fails | Bad connection string or insufficient rights | Fix `DATABASE_URL`, rerun `python scripts\migrate.py` |
| Duplicate data after reseeding | Should not happen: seeding is idempotent | `python scripts\check_schema.py`; reviews are unique on (product, source, source_id) |
| Empty dashboard | Database empty or unreachable | `python scripts\verify_setup.py`, then `python scripts\seed.py` |
| Slow first request / cold start | Render free spins down after 15 min idle | Wait about a minute; paid instances do not sleep |

## Free-tier audit

Figures were checked against public sources in 2026 and change often; confirm before relying on them.

| Component | Service | Free tier | Required? | Potential limitation | Fallback |
|---|---|---|---|---|---|
| Frontend | Vercel Hobby | Free, no card | Yes | Personal, non-commercial use only | Netlify or Cloudflare Pages |
| Backend | Render Free | 512 MB RAM, 0.1 CPU, 750 h/month | Yes | Sleeps after 15 min, about 1 min wake, no embeddings in memory | Run the API locally |
| Database | Supabase Free | 500 MB, 2 projects | Yes | Pauses after 1 week inactive; no backups | Local Postgres with pgvector |
| Vector DB | pgvector in Supabase | Included | Yes | Shares the 500 MB | None needed at demo scale |
| LLM | Gemini API free tier | Quota set per model and account | No | Models retire; quotas not published; free-tier prompts may be used by Google | Deterministic readout, rule-based classification |
| Embeddings | Local MiniLM | Free, open source | For seeding | About 90 MB model; not run on Render free | Keyword search |
| Automation | GitHub Actions | Free for public repos; allowance for private | No | Minutes per month on private repos | Run scripts locally |
| Observability | Structured logs, `/health`; Logfire optional | Free | No | Counters reset on restart | Logs only |
| Data ingestion | GitHub, YouTube Data API, Reddit API | Free quotas, keys needed for YouTube/Reddit | No | Quotas, terms, and API access rules change | Local CSV/JSON and demo data |
| Storage | Supabase Postgres only | Included | Yes | No file storage used | n/a |

No paid service is required for the MVP. LangGraph is an open-source library; no hosted tracing is used.

## Data-source limitations

- **Google Play** has no official review API; the optional connector scrapes public pages and may conflict with Google's terms. It is off by default.
- **Reddit** uses the official API with your own app credentials. Check Reddit's current Data API terms and access rules for your use.
- **YouTube** comments come from videos matching a search query, so expect noise. The free quota is limited per day.
- **GitHub** issues are bug reports and feature requests, not general customer sentiment.
- **Web** collection covers only pages you list, respects `robots.txt`, and stores one record per page.
- Real reviews get rule-based labels unless you run Gemini; labels are heuristics, not human-verified.

## Security notes

- No secrets in code or in the frontend. The backend uses only the database connection string.
- Input validation (Pydantic and FastAPI), parameterized SQLAlchemy queries, request-size limit, CORS allow-list.
- In-process per-IP rate limiting. It is approximate (client IP comes from `X-Forwarded-For`, which can be spoofed) and per instance. Production-scale limiting needs a shared store or an edge limiter.
- Logs never include secrets; sensitive field names are masked.
- Review text is treated as untrusted data in LLM prompts, model-written text has URLs stripped, and evidence cards always come from database rows.
- Rotate any key that was ever pasted into a chat, ticket or commit.

## Observability

Structured logs with a request ID on every request. Each ingestion run records source, start/end time,
records discovered, inserted, skipped, duplicates and errors in `ingestion_runs`. Each copilot request logs request ID,
tools used, latency and success. `/health` reports database, pgvector, table and dimension checks,
request counters, AI call/failure/invalid-JSON counts, and recent ingestion runs.
Optional: install `logfire[fastapi]` and set `LOGFIRE_TOKEN`.

## Limitations and future improvements

- Semantic search is off on the free Render tier; a larger instance or a hosted embedding service would enable it.
- Problem detection for real data depends on clustering quality; threshold tuning and human review would improve it.
- Language support is limited to the rule-based English heuristics; the LLM path handles other languages.
- Add user accounts and a decision log (the `insights` and `investigations` tables are ready for it).
- Add a second product for the comparison tools (the schema is multi-product; the scripts default to one).
- Add end-to-end browser tests.

## Portfolio explanation

**Problem:** feedback is abundant and untrustworthy at a glance. **Approach:** an evidence hierarchy
(review → source → problem → insight) with explicit strength scoring, honest limitations on every view,
and an assistant that may only summarize retrieved data. **Tradeoffs:** local rule-based processing instead of
sending every review to an LLM (cost, speed, reproducibility); a smaller embedding model that runs on a 4 GB GPU;
keyword-only search on tiny hosts instead of paying for memory. **Validation:** automated tests, a verification script,
and demo data with injected duplicates and known problems so detection can be checked against ground truth.

### PM case-study framing

1. Problem definition and user (PM drowning in feedback).
2. Evidence hierarchy and why raw counts mislead.
3. Data collection ethics: official APIs, robots.txt, no scraping workarounds, synthetic demo data clearly labeled.
4. Metrics: evidence strength, growth, source diversity, recency; AI confidence kept separate.
5. Event analysis that reports timing, never causation.
6. Decisions and tradeoffs (cost, memory, hosting limits).
7. Limitations and what you would validate with real users next.

### Portfolio / PM validation checklist

- [ ] One-page problem statement and target user
- [ ] Screenshot walkthrough: Dashboard → Problem → Evidence → source link
- [ ] Short note explaining evidence strength vs AI confidence
- [ ] Before/after event example with the "timing, not cause" wording
- [ ] Architecture diagram and the cost-control pipeline explained
- [ ] Honest limitations list (synthetic data, rule-based labels, free-tier constraints)
- [ ] Live demo links (Vercel, Render) and a note about the cold start
- [ ] A recorded or written user-research plan to validate with real PMs
- [ ] Test and CI status visible on the repository