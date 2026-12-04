from app.ingestion.base import SourceAdapter
from app.ingestion.github import GitHubAdapter
from app.ingestion.google_play import GooglePlayAdapter
from app.ingestion.local import LocalAdapter
from app.ingestion.reddit import RedditAdapter
from app.ingestion.web import WebAdapter
from app.ingestion.youtube import YouTubeAdapter
from app.services.text_normalize import normalize_source_name

ADAPTER_CLASSES: dict[str, type[SourceAdapter]] = {
    "local_import": LocalAdapter,
    "google_play": GooglePlayAdapter,
    "youtube": YouTubeAdapter,
    "reddit": RedditAdapter,
    "github": GitHubAdapter,
    "web": WebAdapter,
}


def get_adapter(source: str, *, path: str | None = None) -> SourceAdapter:
    """Build an adapter from a CLI/API source name ('local' is accepted as an alias)."""
    name = normalize_source_name(source)
    if name not in ADAPTER_CLASSES:
        raise KeyError(f"Unknown source '{source}'. Choose from: local, google_play, youtube, reddit, github, web")
    if name == "local_import":
        return LocalAdapter(path)
    return ADAPTER_CLASSES[name]()