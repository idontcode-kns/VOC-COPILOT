"""GitHub issues via the public REST API. GITHUB_TOKEN is optional (raises rate limits)."""

from collections.abc import Iterator

from app.config import get_settings
from app.ingestion.base import ConnectorError, RawRecord, SourceAdapter, http_request

MAX_PAGES = 10


class GitHubAdapter(SourceAdapter):
    name = "github"
    display_name = "GitHub"
    support_level = "SUPPORTED_DIRECTLY"
    description = "Public issues via the GitHub REST API. GITHUB_TOKEN is optional."

    def fetch(self, limit: int) -> Iterator[RawRecord]:
        settings = get_settings()
        repo = settings.github_repo
        headers = {
            "Accept": "application/vnd.github+json",
            "User-Agent": "copilot-pulse/0.1",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        if settings.github_token:
            headers["Authorization"] = f"Bearer {settings.github_token}"

        yielded = 0
        for page in range(1, MAX_PAGES + 1):
            if yielded >= limit:
                break
            response = http_request(
                "GET",
                f"https://api.github.com/repos/{repo}/issues",
                headers=headers,
                params={
                    "state": "all",
                    "sort": "created",
                    "direction": "desc",
                    "per_page": 100,
                    "page": page,
                },
            )
            if response.status_code == 404:
                raise ConnectorError(f"GitHub repository '{repo}' not found")
            if response.status_code in (403, 429):
                raise ConnectorError(
                    "GitHub rate limit or access denied (set GITHUB_TOKEN to raise the limit)"
                )
            if response.status_code != 200:
                raise ConnectorError(f"GitHub API error (HTTP {response.status_code})")

            items = response.json()
            if not items:
                break
            for item in items:
                if "pull_request" in item:
                    continue
                title = (item.get("title") or "").strip()
                body = (item.get("body") or "").strip()
                number = item.get("number")
                if not title or number is None:
                    continue
                reactions = item.get("reactions") or {}
                yield RawRecord(
                    source_id=f"{repo}#{number}",
                    text=f"{title}\n\n{body[:3000]}" if body else title,
                    title=title,
                    source_url=item.get("html_url"),
                    author=(item.get("user") or {}).get("login"),
                    published_at=item.get("created_at"),
                    helpful_count=int(reactions.get("total_count") or 0),
                    platform="github",
                    extra={"repo": repo, "state": item.get("state")},
                )
                yielded += 1
                if yielded >= limit:
                    break