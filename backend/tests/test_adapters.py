import json
from datetime import UTC, datetime
from types import SimpleNamespace

import pytest

from app.ingestion.github import GitHubAdapter
from app.ingestion.google_play import GooglePlayAdapter
from app.ingestion.local import LocalAdapter
from app.ingestion.reddit import RedditAdapter
from app.ingestion.registry import get_adapter
from app.ingestion.web import WebAdapter, extract_page
from app.ingestion.youtube import YouTubeAdapter
from app.services.ingest_pipeline import parse_datetime


def test_youtube_disabled_without_key(monkeypatch):
    monkeypatch.setattr("app.ingestion.youtube.get_settings", lambda: SimpleNamespace(youtube_api_key=None))
    status = YouTubeAdapter().check()
    assert status.status == "disabled"
    assert "YOUTUBE_API_KEY" in status.configuration_required
    assert "not configured" in status.message


def test_reddit_disabled_without_credentials(monkeypatch):
    monkeypatch.setattr(
        "app.ingestion.reddit.get_settings",
        lambda: SimpleNamespace(reddit_client_id=None, reddit_client_secret=None),
    )
    status = RedditAdapter().check()
    assert status.status == "disabled"
    assert set(status.configuration_required) == {"REDDIT_CLIENT_ID", "REDDIT_CLIENT_SECRET"}


def test_google_play_disabled_by_default(monkeypatch):
    monkeypatch.setattr(
        "app.ingestion.google_play.get_settings", lambda: SimpleNamespace(enable_google_play=False)
    )
    assert GooglePlayAdapter().check().status == "disabled"


def test_web_disabled_without_urls(monkeypatch):
    monkeypatch.setattr("app.ingestion.web.get_settings", lambda: SimpleNamespace(web_source_urls=""))
    assert WebAdapter().check().status == "disabled"


def test_github_ready_without_token():
    assert GitHubAdapter().check().status == "ready"


def test_local_adapter_reads_csv(tmp_path):
    path = tmp_path / "in.csv"
    path.write_text(
        "source_id,text,rating,is_demo\n"
        "a1,Great tool,5,true\n"
        ",No id here,2,false\n",
        encoding="utf-8",
    )
    records = list(LocalAdapter(str(path)).fetch(100))
    assert len(records) == 2
    assert records[0].source_id == "a1" and records[0].rating == 5.0 and records[0].is_demo
    assert records[1].source_id.startswith("local-")


def test_local_adapter_reads_json(tmp_path):
    path = tmp_path / "in.json"
    path.write_text(json.dumps({"reviews": [{"id": "x", "text": "Slow app"}]}), encoding="utf-8")
    records = list(LocalAdapter(str(path)).fetch(100))
    assert [r.source_id for r in records] == ["x"]


def test_local_adapter_missing_file_reports_not_ready(tmp_path):
    status = LocalAdapter(str(tmp_path / "nope.csv")).check()
    assert status.status == "disabled"


def test_registry_local_alias():
    assert get_adapter("local").name == "local_import"


def test_registry_unknown_source():
    with pytest.raises(KeyError):
        get_adapter("myspace")


def test_web_extract_page_ignores_scripts_and_nav():
    html = (
        "<html><head><title>My Page</title><script>var x=1;</script></head>"
        "<body><nav>Menu</nav><p>Hello   world</p></body></html>"
    )
    title, text = extract_page(html)
    assert title == "My Page"
    assert text == "Hello world"


def test_parse_datetime_handles_naive_zulu_and_garbage():
    assert parse_datetime("2026-01-02T03:04:05Z").tzinfo is not None
    assert parse_datetime(datetime(2026, 1, 2)).tzinfo == UTC
    assert parse_datetime(None) is None
    assert parse_datetime("not a date") is None