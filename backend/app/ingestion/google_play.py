"""Google Play reviews via the unofficial google-play-scraper package.

OPTIONAL and disabled by default: Google offers no public API for reading reviews of
apps you do not own, so this scrapes public pages. Enable only if you accept that.
"""

from collections.abc import Iterator

from app.config import get_settings
from app.ingestion.base import ConnectorError, RawRecord, SourceAdapter


class GooglePlayAdapter(SourceAdapter):
    name = "google_play"
    display_name = "Google Play"
    support_level = "OPTIONAL"
    description = "Unofficial scraper of public app reviews. Off unless ENABLE_GOOGLE_PLAY=true."

    def missing_config(self) -> list[str]:
        return [] if get_settings().enable_google_play else ["ENABLE_GOOGLE_PLAY=true"]

    def fetch(self, limit: int) -> Iterator[RawRecord]:
        try:
            from google_play_scraper import Sort, reviews
        except ImportError as exc:
            raise ConnectorError("google-play-scraper is not installed") from exc

        app_id = get_settings().google_play_app_id
        try:
            items, _token = reviews(app_id, lang="en", country="us", sort=Sort.NEWEST, count=limit)
        except Exception as exc:
            raise ConnectorError(f"Google Play fetch failed ({type(exc).__name__})") from exc

        for item in items:
            review_id = item.get("reviewId")
            text = item.get("content")
            if not review_id or not text:
                continue
            yield RawRecord(
                source_id=review_id,
                text=text,
                source_url=f"https://play.google.com/store/apps/details?id={app_id}&reviewId={review_id}",
                rating=item.get("score"),
                author=item.get("userName"),
                published_at=item.get("at"),
                helpful_count=int(item.get("thumbsUpCount") or 0),
                version=item.get("reviewCreatedVersion") or item.get("appVersion"),
                platform="android",
                country="US",
                language="en",
            )