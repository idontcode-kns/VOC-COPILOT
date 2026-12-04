"""Public web pages the operator is entitled to collect from.

SUPPORTED_WITH_AUTHORIZATION: you list the URLs in WEB_SOURCE_URLS and you are responsible
for having permission. The adapter always checks robots.txt, identifies itself honestly,
waits between requests, and skips anything that returns 401/403/429 or is not HTML.
It never attempts to get around logins, paywalls, CAPTCHAs, or anti-bot systems.

Limitation: each page becomes ONE record (title + visible text), not individual comments.
"""

import hashlib
import time
from collections.abc import Iterator
from html.parser import HTMLParser
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

from app.config import get_settings
from app.ingestion.base import ConnectorError, RawRecord, SourceAdapter, http_request, logger

USER_AGENT = "copilot-pulse/0.1 (research; respects robots.txt)"
MAX_TEXT_CHARS = 4000
_SKIP_TAGS = {"script", "style", "noscript", "svg", "nav", "header", "footer", "aside", "form"}


class _PageParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self._skip_depth = 0
        self._in_title = False
        self.title_parts: list[str] = []
        self.text_parts: list[str] = []

    def handle_starttag(self, tag: str, attrs) -> None:  # type: ignore[no-untyped-def]
        if tag in _SKIP_TAGS:
            self._skip_depth += 1
        elif tag == "title":
            self._in_title = True

    def handle_endtag(self, tag: str) -> None:
        if tag in _SKIP_TAGS and self._skip_depth > 0:
            self._skip_depth -= 1
        elif tag == "title":
            self._in_title = False

    def handle_data(self, data: str) -> None:
        if self._in_title:
            self.title_parts.append(data)
        elif self._skip_depth == 0:
            self.text_parts.append(data)


def extract_page(html: str) -> tuple[str, str]:
    """Return (title, visible_text) from raw HTML."""
    parser = _PageParser()
    parser.feed(html)
    title = " ".join(" ".join(parser.title_parts).split())
    text = " ".join(" ".join(parser.text_parts).split())[:MAX_TEXT_CHARS]
    return title, text


def _robots_allows(url: str) -> bool:
    parts = urlparse(url)
    robots_url = f"{parts.scheme}://{parts.netloc}/robots.txt"
    try:
        response = http_request("GET", robots_url, headers={"User-Agent": USER_AGENT}, retries=0)
    except ConnectorError:
        return False  # cannot verify permission, so do not fetch
    if response.status_code in (401, 403) or response.status_code >= 500:
        return False
    if response.status_code >= 400:
        return True  # no robots.txt published
    parser = RobotFileParser()
    parser.parse(response.text.splitlines())
    return parser.can_fetch(USER_AGENT, url)


class WebAdapter(SourceAdapter):
    name = "web"
    display_name = "Web"
    support_level = "SUPPORTED_WITH_AUTHORIZATION"
    description = "Public pages listed in WEB_SOURCE_URLS. robots.txt is always checked."

    @staticmethod
    def _urls() -> list[str]:
        raw = get_settings().web_source_urls or ""
        return [u.strip() for u in raw.split(",") if u.strip()]

    def missing_config(self) -> list[str]:
        return [] if self._urls() else ["WEB_SOURCE_URLS"]

    def fetch(self, limit: int) -> Iterator[RawRecord]:
        yielded = 0
        for url in self._urls():
            if yielded >= limit:
                break
            if urlparse(url).scheme not in ("http", "https"):
                logger.warning("web_url_skipped", extra={"reason": "unsupported scheme"})
                continue
            if not _robots_allows(url):
                logger.warning("web_url_skipped", extra={"url": url, "reason": "robots.txt"})
                continue
            time.sleep(1.0)
            try:
                response = http_request("GET", url, headers={"User-Agent": USER_AGENT}, retries=1)
            except ConnectorError:
                continue
            content_type = response.headers.get("content-type", "")
            if response.status_code != 200 or "html" not in content_type:
                logger.warning(
                    "web_url_skipped", extra={"url": url, "status": response.status_code}
                )
                continue
            title, text = extract_page(response.text)
            if not text:
                continue
            yield RawRecord(
                source_id=hashlib.sha1(url.encode()).hexdigest()[:16],
                text=f"{title}\n\n{text}" if title else text,
                title=title or None,
                source_url=url,
                platform="web",
            )
            yielded += 1