"""YouTube comments via the YouTube Data API v3 (free daily quota, needs YOUTUBE_API_KEY).

Quota note: one search call costs 100 units and each comment page costs 1 unit, so a
default run uses about 105 of the 10,000 free daily units.
Comments are on arbitrary videos matching the search query, so expect noise.
"""

from collections.abc import Iterator

from app.config import get_settings
from app.ingestion.base import ConnectorError, RawRecord, SourceAdapter, http_request, logger

API_BASE = "https://www.googleapis.com/youtube/v3"
_FATAL_REASONS = {
    "quotaExceeded",
    "dailyLimitExceeded",
    "rateLimitExceeded",
    "keyInvalid",
    "accessNotConfigured",
}


def _error_reason(response) -> str:  # type: ignore[no-untyped-def]
    try:
        return response.json()["error"]["errors"][0]["reason"]
    except Exception:
        return f"http_{response.status_code}"


class YouTubeAdapter(SourceAdapter):
    name = "youtube"
    display_name = "YouTube"
    support_level = "SUPPORTED_WITH_USER_API_KEY"
    description = "Comments via the YouTube Data API. Requires YOUTUBE_API_KEY."

    def missing_config(self) -> list[str]:
        return [] if get_settings().youtube_api_key else ["YOUTUBE_API_KEY"]

    def fetch(self, limit: int) -> Iterator[RawRecord]:
        settings = get_settings()
        key = {"key": settings.youtube_api_key}

        search = http_request(
            "GET",
            f"{API_BASE}/search",
            params={
                **key,
                "part": "snippet",
                "type": "video",
                "q": settings.youtube_search_query,
                "order": "date",
                "maxResults": max(1, min(settings.youtube_max_videos, 10)),
            },
        )
        if search.status_code != 200:
            raise ConnectorError(f"YouTube search failed: {_error_reason(search)}")

        videos: list[tuple[str, str]] = []
        for item in search.json().get("items", []):
            video_id = (item.get("id") or {}).get("videoId")
            if video_id:
                videos.append((video_id, (item.get("snippet") or {}).get("title", "")))

        remaining = limit
        for video_id, video_title in videos:
            if remaining <= 0:
                break
            response = http_request(
                "GET",
                f"{API_BASE}/commentThreads",
                params={
                    **key,
                    "part": "snippet",
                    "videoId": video_id,
                    "order": "time",
                    "textFormat": "plainText",
                    "maxResults": min(100, remaining),
                },
            )
            if response.status_code != 200:
                reason = _error_reason(response)
                if reason in _FATAL_REASONS:
                    raise ConnectorError(f"YouTube API error: {reason}")
                logger.warning("youtube_video_skipped", extra={"video_id": video_id, "reason": reason})
                continue

            for item in response.json().get("items", []):
                try:
                    top = item["snippet"]["topLevelComment"]
                    snippet = top["snippet"]
                    comment_id = top["id"]
                except (KeyError, TypeError):
                    continue
                text = snippet.get("textOriginal") or snippet.get("textDisplay") or ""
                yield RawRecord(
                    source_id=comment_id,
                    text=text,
                    source_url=f"https://www.youtube.com/watch?v={video_id}&lc={comment_id}",
                    author=snippet.get("authorDisplayName"),
                    published_at=snippet.get("publishedAt"),
                    helpful_count=int(snippet.get("likeCount") or 0),
                    platform="web",
                    extra={"video_id": video_id, "video_title": video_title},
                )
                remaining -= 1
                if remaining <= 0:
                    break