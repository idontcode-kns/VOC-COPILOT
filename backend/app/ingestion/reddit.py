"""Reddit posts via Reddit's official OAuth API (app-only auth).

Needs REDDIT_CLIENT_ID and REDDIT_CLIENT_SECRET from a "script" app you register at
https://www.reddit.com/prefs/apps, and a descriptive REDDIT_USER_AGENT.
Review Reddit's Data API terms for your intended use; this connector is meant for
low-volume, non-commercial research.
"""

from collections.abc import Iterator

from app.config import get_settings
from app.ingestion.base import ConnectorError, RawRecord, SourceAdapter, http_request, logger

TOKEN_URL = "https://www.reddit.com/api/v1/access_token"
API_BASE = "https://oauth.reddit.com"


class RedditAdapter(SourceAdapter):
    name = "reddit"
    display_name = "Reddit"
    support_level = "SUPPORTED_WITH_USER_API_KEY"
    description = "Posts via Reddit's API. Requires REDDIT_CLIENT_ID and REDDIT_CLIENT_SECRET."

    def missing_config(self) -> list[str]:
        settings = get_settings()
        missing = []
        if not settings.reddit_client_id:
            missing.append("REDDIT_CLIENT_ID")
        if not settings.reddit_client_secret:
            missing.append("REDDIT_CLIENT_SECRET")
        return missing

    def _token(self) -> str:
        settings = get_settings()
        response = http_request(
            "POST",
            TOKEN_URL,
            auth=(settings.reddit_client_id, settings.reddit_client_secret),
            data={"grant_type": "client_credentials"},
            headers={"User-Agent": settings.reddit_user_agent},
        )
        if response.status_code != 200:
            raise ConnectorError(f"Reddit authentication failed (HTTP {response.status_code})")
        token = response.json().get("access_token")
        if not token:
            raise ConnectorError("Reddit authentication returned no access token")
        return token

    def fetch(self, limit: int) -> Iterator[RawRecord]:
        settings = get_settings()
        token = self._token()
        headers = {"Authorization": f"bearer {token}", "User-Agent": settings.reddit_user_agent}
        subreddits = [s.strip() for s in settings.reddit_subreddits.split(",") if s.strip()]

        remaining = limit
        for sub in subreddits:
            if remaining <= 0:
                break
            response = http_request(
                "GET",
                f"{API_BASE}/r/{sub}/search",
                headers=headers,
                params={
                    "q": settings.reddit_search_query,
                    "restrict_sr": 1,
                    "sort": "new",
                    "limit": min(100, remaining),
                    "raw_json": 1,
                },
            )
            if response.status_code == 429:
                raise ConnectorError("Reddit rate limit reached; try again later")
            if response.status_code != 200:
                logger.warning(
                    "reddit_subreddit_skipped",
                    extra={"subreddit": sub, "status": response.status_code},
                )
                continue

            for child in response.json().get("data", {}).get("children", []):
                data = child.get("data") or {}
                post_id = data.get("name")
                title = (data.get("title") or "").strip()
                body = (data.get("selftext") or "").strip()
                if not post_id or not title or data.get("over_18"):
                    continue
                if body in ("[removed]", "[deleted]"):
                    body = ""
                permalink = data.get("permalink")
                yield RawRecord(
                    source_id=post_id,
                    text=f"{title}\n\n{body}" if body else title,
                    title=title,
                    source_url=f"https://www.reddit.com{permalink}" if permalink else None,
                    author=data.get("author"),
                    published_at=_epoch_to_iso(data.get("created_utc")),
                    helpful_count=max(0, int(data.get("score") or 0)),
                    platform="web",
                    extra={"subreddit": data.get("subreddit", sub)},
                )
                remaining -= 1
                if remaining <= 0:
                    break


def _epoch_to_iso(value: object) -> str | None:
    from datetime import UTC, datetime

    try:
        return datetime.fromtimestamp(float(value), tz=UTC).isoformat()  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return None