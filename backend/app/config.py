"""Application settings, loaded from environment variables and the repo-root .env file."""

from functools import lru_cache
from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# backend/app/config.py -> parents[2] is the repository root
REPO_ROOT = Path(__file__).resolve().parents[2]

# Must match vector(384) in migrations/001_init.sql
EMBEDDING_DIM = 384

_PG_PREFIXES = ("postgresql+psycopg://", "postgresql://", "postgres://")


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=REPO_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # Core
    app_env: str = "local"
    log_level: str = "INFO"
    log_json: bool = False
    cors_origins: str = "http://localhost:3000"
    default_product_slug: str = "microsoft-copilot"

    # Protection (in-process; see app/utils/ratelimit.py)
    rate_limit_per_minute: int = 120
    copilot_rate_limit_per_minute: int = 10
    max_request_body_bytes: int = 65536

    # Search: set false on hosts too small to load the embedding model (Render free, 512 MB)
    semantic_search_enabled: bool = True

    # Database
    database_url: str | None = None
    db_pool_size: int = 3

    # Embeddings
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    embedding_dim: int = EMBEDDING_DIM
    embedding_device: str = "auto"
    embedding_batch_size: int = 64

    # LLM. "gemini-flash-latest" is an alias to the current Flash model, so it survives
    # model retirements. Confirm what your free key can use with scripts\test_gemini.py.
    gemini_api_key: str | None = None
    gemini_model: str = "gemini-flash-latest"

    # Connectors
    youtube_api_key: str | None = None
    reddit_client_id: str | None = None
    reddit_client_secret: str | None = None
    reddit_user_agent: str = "copilot-pulse/0.1"
    github_token: str | None = None
    github_repo: str = "microsoft/vscode-copilot-release"
    enable_google_play: bool = False
    google_play_app_id: str = "com.microsoft.copilot"
    youtube_search_query: str = "Microsoft Copilot review"
    youtube_max_videos: int = 5
    reddit_subreddits: str = "copilot,MicrosoftCopilot"
    reddit_search_query: str = "Copilot"
    web_source_urls: str = ""

    # Observability
    logfire_token: str | None = None

    @field_validator(
        "database_url",
        "gemini_api_key",
        "youtube_api_key",
        "reddit_client_id",
        "reddit_client_secret",
        "github_token",
        "logfire_token",
        mode="before",
    )
    @classmethod
    def _empty_to_none(cls, value: object) -> object:
        if isinstance(value, str) and not value.strip():
            return None
        return value

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip().rstrip("/") for o in self.cors_origins.split(",") if o.strip()]

    def _url_remainder(self) -> str | None:
        if not self.database_url:
            return None
        url = self.database_url.strip()
        for prefix in _PG_PREFIXES:
            if url.startswith(prefix):
                return url[len(prefix) :]
        raise ValueError("DATABASE_URL must start with postgresql:// or postgres://")

    @property
    def sqlalchemy_url(self) -> str | None:
        """URL for SQLAlchemy using the psycopg (v3) driver."""
        rest = self._url_remainder()
        return f"postgresql+psycopg://{rest}" if rest else None

    @property
    def psycopg_url(self) -> str | None:
        """Plain libpq-style URL for direct psycopg connections."""
        rest = self._url_remainder()
        return f"postgresql://{rest}" if rest else None

    @property
    def gemini_configured(self) -> bool:
        return bool(self.gemini_api_key)


@lru_cache
def get_settings() -> Settings:
    return Settings()