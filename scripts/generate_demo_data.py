"""Generate the synthetic demo dataset for Copilot Pulse.

Deterministic (fixed seed) so the same command always produces the same data,
which is what makes scripts/seed.py idempotent on re-runs.

Usage (from repo root):
    python scripts\\generate_demo_data.py

Writes:
    data/demo_reviews.csv   (1,200 rows)
    data/demo_events.csv    (7 rows)

Every row is explicitly synthetic: is_demo=true, and review source_url values
use the non-resolving https://demo.local/... domain rather than a real
Google Play / Reddit / YouTube URL, so demo evidence is never mistaken for a
real customer review.
"""

import csv
import random
from datetime import UTC, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
SEED = 20260101
NUM_REVIEWS = 1200
NOW = datetime.now(UTC)

random.seed(SEED)

PRODUCT_SLUG = "microsoft-copilot"
PRODUCT_NAME = "Microsoft Copilot"
COMPANY = "Microsoft"

THEMES = [
    "performance", "reliability", "ux", "authentication", "pricing", "accuracy",
    "ai-quality", "integrations", "office-integration", "mobile-experience",
    "desktop-experience", "developer-experience", "privacy", "enterprise-controls",
    "usage-limits", "notifications", "search", "context-retention",
]
THEME_NAMES = {
    "performance": "Performance", "reliability": "Reliability", "ux": "UX",
    "authentication": "Authentication", "pricing": "Pricing", "accuracy": "Accuracy",
    "ai-quality": "AI Quality", "integrations": "Integrations",
    "office-integration": "Office Integration", "mobile-experience": "Mobile Experience",
    "desktop-experience": "Desktop Experience", "developer-experience": "Developer Experience",
    "privacy": "Privacy", "enterprise-controls": "Enterprise Controls",
    "usage-limits": "Usage Limits", "notifications": "Notifications", "search": "Search",
    "context-retention": "Context Retention",
}

SOURCES = ["google_play", "reddit", "youtube", "github", "web", "local_import"]
PLATFORMS = ["web", "ios", "android", "windows_desktop", "vscode"]
COUNTRIES = ["US", "GB", "IN", "DE", "BR", "CA", "AU", "FR", "JP"]
VERSIONS = ["2025.11", "2025.12", "2026.1", "2026.2", "2026.3", "2026.4"]

# trend: how mentions are distributed over the 18-month window
# "emerging"=weighted to last 60d, "growing"=linear increase, "stable"=uniform, "declining"=weighted to older
PROBLEMS = [
    {"title": "Copilot responses are noticeably slower during peak hours", "theme": "performance",
     "severity": "high", "trend": "growing", "weight": 70},
    {"title": "Mobile app disconnects mid-conversation", "theme": "reliability",
     "severity": "high", "trend": "emerging", "weight": 55},
    {"title": "Redesigned sidebar is confusing to navigate", "theme": "ux",
     "severity": "medium", "trend": "stable", "weight": 45},
    {"title": "Login gets stuck in a redirect loop with a work account", "theme": "authentication",
     "severity": "critical", "trend": "emerging", "weight": 40},
    {"title": "Charged after the free trial ended without clear warning", "theme": "pricing",
     "severity": "high", "trend": "stable", "weight": 50},
    {"title": "Code suggestions are subtly wrong in Python", "theme": "accuracy",
     "severity": "high", "trend": "growing", "weight": 60},
    {"title": "Answers include citations that don't actually support the claim", "theme": "ai-quality",
     "severity": "high", "trend": "emerging", "weight": 58},
    {"title": "Outlook add-in fails to load recent emails", "theme": "office-integration",
     "severity": "medium", "trend": "declining", "weight": 35},
    {"title": "Excel plugin crashes on large spreadsheets", "theme": "office-integration",
     "severity": "high", "trend": "stable", "weight": 38},
    {"title": "Android app loses the session after backgrounding", "theme": "mobile-experience",
     "severity": "medium", "trend": "growing", "weight": 42},
    {"title": "Desktop app uses excessive memory over long sessions", "theme": "desktop-experience",
     "severity": "medium", "trend": "stable", "weight": 36},
    {"title": "VS Code extension conflicts with other installed extensions", "theme": "developer-experience",
     "severity": "medium", "trend": "declining", "weight": 30},
    {"title": "Unclear whether chat history is used for model training", "theme": "privacy",
     "severity": "high", "trend": "stable", "weight": 33},
    {"title": "Admin console lacks per-team permission controls", "theme": "enterprise-controls",
     "severity": "medium", "trend": "stable", "weight": 28},
    {"title": "Daily usage limit is reached too quickly on the free tier", "theme": "usage-limits",
     "severity": "medium", "trend": "growing", "weight": 48},
    {"title": "Notification volume from the app feels excessive", "theme": "notifications",
     "severity": "low", "trend": "declining", "weight": 24},
    {"title": "Search results ignore the current conversation's context", "theme": "search",
     "severity": "medium", "trend": "emerging", "weight": 37},
    {"title": "Copilot forgets instructions given earlier in a long conversation", "theme": "context-retention",
     "severity": "high", "trend": "growing", "weight": 52},
    {"title": "Voice input misrecognizes technical terminology", "theme": "accuracy",
     "severity": "low", "trend": "stable", "weight": 20},
    {"title": "Dark mode has low-contrast text in several screens", "theme": "ux",
     "severity": "low", "trend": "declining", "weight": 22},
]

POSITIVE_TEMPLATES = [
    "Copilot has genuinely sped up my {task}, I'm impressed with how {quality} it is.",
    "The {feature} feature works exactly as expected. {quality} experience overall.",
    "Really happy with the recent improvements to {feature}. Feels much more {quality}.",
    "Switched from a competitor and Copilot's {feature} is noticeably better.",
    "Using this daily for {task} now, it's become an essential part of my workflow.",
]
NEGATIVE_TEMPLATES = [
    "{problem}. This has been happening for about {duration} and it's frustrating.",
    "Ever since the {version} update, {problem_lower}",
    "Reporting this because it keeps happening: {problem_lower}",
    "{problem}. Would love to see this fixed soon, it's affecting my {task}.",
    "Not sure if others are seeing this too, but {problem_lower}",
]
NEUTRAL_TEMPLATES = [
    "Mixed feelings about the latest update. {feature} is better but {problem_lower}",
    "It's fine overall, does the job for {task}, though {problem_lower}",
    "Some good and some bad: {feature} improved, but I've also noticed that {problem_lower}",
]

TASKS = ["writing emails", "debugging code", "summarizing documents", "drafting reports",
         "researching topics", "planning my week", "reviewing pull requests"]
FEATURES = ["chat", "code completion", "document summarization", "meeting notes", "web search",
            "image generation", "voice assistant"]
QUALITIES = ["fast", "reliable", "accurate", "smooth", "intuitive"]
DURATIONS = ["a few days", "about a week", "two weeks", "since the last update", "a month now"]

AUTHOR_FIRST = ["Alex", "Jordan", "Sam", "Taylor", "Priya", "Wei", "Fatima", "Lucas", "Nina", "Omar",
                "Chen", "Maria", "Kwame", "Yuki", "Diego", "Elena", "Raj", "Sofia"]


def weighted_days_ago(trend: str, window_days: int = 540) -> int:
    if trend == "emerging":
        return int(random.triangular(0, 60, 5))
    if trend == "growing":
        return int(random.triangular(0, window_days, window_days * 0.15))
    if trend == "declining":
        return int(random.triangular(0, window_days, window_days * 0.85))
    return random.randint(0, window_days)


def make_event_rows() -> list[dict]:
    events = [
        ("Copilot 2026.3 released with context-retention improvements", "feature_release", 45,
         "Adds longer conversation memory and improved instruction-following."),
        ("Redesigned chat sidebar rolled out to all users", "ui_redesign", 130,
         "New navigation layout for switching between conversations."),
        ("Free tier daily usage limits reduced", "policy_change", 95,
         "Free tier daily message allowance lowered; unlimited remains on paid plans."),
        ("Copilot integrated into Outlook and Excel", "integration_release", 260,
         "Native add-ins for Outlook and Excel became generally available."),
        ("Underlying model updated to improve reasoning on code tasks", "model_update", 70,
         "Backend model update targeting code generation and debugging accuracy."),
        ("Brief service outage affecting chat responses", "outage", 20,
         "A approximately 90-minute partial outage affected chat responses in some regions."),
        ("New enterprise admin console launched", "launch", 310,
         "Centralized admin console for enterprise tenant management."),
    ]
    rows = []
    for title, etype, days_ago, desc in events:
        published = NOW - timedelta(days=days_ago)
        rows.append({
            "product": PRODUCT_SLUG,
            "title": title,
            "description": desc,
            "event_type": etype,
            "published_at": published.isoformat(),
            "source_url": "",
            "source_name": "Copilot Pulse demo dataset",
            "is_demo": "true",
        })
    return rows


def pick_problem() -> dict:
    weights = [p["weight"] for p in PROBLEMS]
    return random.choices(PROBLEMS, weights=weights, k=1)[0]


def make_text(sentiment: str, problem: dict | None) -> str:
    theme = problem["theme"] if problem else random.choice(THEMES)
    ctx = {
        "task": random.choice(TASKS),
        "feature": random.choice(FEATURES),
        "quality": random.choice(QUALITIES),
        "duration": random.choice(DURATIONS),
        "version": random.choice(VERSIONS),
        "problem": problem["title"] if problem else "",
        "problem_lower": (problem["title"][0].lower() + problem["title"][1:] + ".") if problem else
                          "nothing specific stands out either way.",
    }
    if sentiment == "positive":
        template = random.choice(POSITIVE_TEMPLATES)
    elif sentiment == "negative" and problem:
        template = random.choice(NEGATIVE_TEMPLATES)
    else:
        template = random.choice(NEUTRAL_TEMPLATES)
    return template.format(**ctx), theme


def sentiment_score(sentiment: str) -> float:
    if sentiment == "positive":
        return round(random.uniform(0.4, 0.95), 3)
    if sentiment == "negative":
        return round(random.uniform(-0.95, -0.4), 3)
    if sentiment == "mixed":
        return round(random.uniform(-0.2, 0.2), 3)
    return round(random.uniform(-0.1, 0.1), 3)


def rating_for(sentiment: str) -> int:
    return {
        "positive": random.choices([4, 5], weights=[35, 65])[0],
        "negative": random.choices([1, 2], weights=[55, 45])[0],
        "mixed": 3,
        "neutral": random.choices([3, 4], weights=[60, 40])[0],
    }[sentiment]


def make_review_rows() -> list[dict]:
    rows = []
    exact_dupe_pool: list[dict] = []

    for i in range(NUM_REVIEWS):
        sentiment = random.choices(
            ["positive", "negative", "neutral", "mixed"], weights=[50, 32, 10, 8]
        )[0]
        problem = pick_problem() if sentiment in ("negative", "mixed") else (
            pick_problem() if random.random() < 0.15 else None
        )
        text, theme = make_text(sentiment, problem)
        trend = problem["trend"] if problem else "stable"
        published = NOW - timedelta(
            days=weighted_days_ago(trend), hours=random.randint(0, 23), minutes=random.randint(0, 59)
        )
        source = random.choice(SOURCES)
        source_id = f"demo-{i:05d}"
        row = {
            "source": source,
            "source_id": source_id,
            "source_url": f"https://demo.local/{source}/reviews/{source_id}",
            "company": COMPANY,
            "product": PRODUCT_SLUG,
            "title": "",
            "text": text,
            "rating": rating_for(sentiment),
            "author": f"{random.choice(AUTHOR_FIRST)}{random.randint(10, 999)}",
            "published_at": published.isoformat(),
            "language": "en",
            "sentiment": sentiment,
            "sentiment_score": sentiment_score(sentiment),
            "theme": theme,
            "problem": problem["title"] if problem else "",
            "severity": problem["severity"] if problem else "",
            "version": random.choice(VERSIONS),
            "country": random.choice(COUNTRIES),
            "platform": random.choice(PLATFORMS),
            "helpful_count": random.choices([0, 1, 2, 5, 10, 25], weights=[40, 25, 15, 10, 7, 3])[0],
            "is_demo": "true",
        }
        rows.append(row)
        if problem and random.random() < 0.06:
            exact_dupe_pool.append(row)

    # Inject exact duplicates (same text, different source_id) to exercise exact-hash dedup.
    for j, original in enumerate(exact_dupe_pool):
        dupe = dict(original)
        dupe["source_id"] = f"demo-dup-{j:04d}"
        dupe["source_url"] = f"https://demo.local/{dupe['source']}/reviews/{dupe['source_id']}"
        published = datetime.fromisoformat(original["published_at"]) + timedelta(days=random.randint(1, 10))
        dupe["published_at"] = published.isoformat()
        rows.append(dupe)

    random.shuffle(rows)
    return rows


def main() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    review_rows = make_review_rows()
    review_fields = list(review_rows[0].keys())
    reviews_path = DATA_DIR / "demo_reviews.csv"
    with reviews_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=review_fields)
        writer.writeheader()
        writer.writerows(review_rows)

    event_rows = make_event_rows()
    events_path = DATA_DIR / "demo_events.csv"
    with events_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(event_rows[0].keys()))
        writer.writeheader()
        writer.writerows(event_rows)

    print(f"PASS: wrote {len(review_rows)} reviews to {reviews_path}")
    print(f"PASS: wrote {len(event_rows)} events to {events_path}")
    print("NOTE: all records are synthetic demo data (is_demo=true, source_url uses demo.local).")


if __name__ == "__main__":
    main()