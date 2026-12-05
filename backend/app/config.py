"""Application settings. Configuration comes only from environment variables (or the repo-root .env)."""

from functools import lru_cache
from pathlib import Path

from pydantic import SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[2]
FRONTEND_DIST = REPO_ROOT / "frontend" / "dist"


def normalize_db_url(url: str) -> str:
    """Accept postgres:// / postgresql:// URLs (as Neon shows them) and force the psycopg 3 driver."""
    for prefix in ("postgres://", "postgresql://"):
        if url.startswith(prefix):
            return "postgresql+psycopg://" + url[len(prefix) :]
    return url


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=REPO_ROOT / ".env",
        env_file_encoding="utf-8",
        env_ignore_empty=True,  # an empty value in .env counts as "not set"
        extra="ignore",
    )

    database_url: str
    database_url_direct: str | None = None
    test_database_url: str | None = None
    test_database_url_direct: str | None = None

    app_password: SecretStr
    session_secret: SecretStr
    session_max_age_days: int = 30

    finnhub_api_key: SecretStr | None = None
    indian_stock_api_key: SecretStr | None = None

    ntfy_topic: SecretStr | None = None
    ntfy_server: str = "https://ntfy.sh"
    ntfy_token: SecretStr | None = None
    app_base_url: str | None = None

    enable_scheduler: bool = True
    sample_alerts: bool = False
    log_level: str = "INFO"

    @field_validator(
        "database_url", "database_url_direct", "test_database_url", "test_database_url_direct"
    )
    @classmethod
    def _normalize_url(cls, v: str | None) -> str | None:
        return normalize_db_url(v) if v else v

    @field_validator("session_secret")
    @classmethod
    def _secret_long_enough(cls, v: SecretStr) -> SecretStr:
        if len(v.get_secret_value()) < 32:
            raise ValueError("SESSION_SECRET must be at least 32 characters")
        return v

    @property
    def migration_url(self) -> str:
        return self.database_url_direct or self.database_url

    def secret_values(self) -> list[str]:
        """Every configured secret, for log masking."""
        out = []
        for s in (
            self.app_password,
            self.session_secret,
            self.finnhub_api_key,
            self.indian_stock_api_key,
            self.ntfy_topic,
            self.ntfy_token,
        ):
            if s is not None and len(s.get_secret_value()) >= 4:
                out.append(s.get_secret_value())
        return out


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]
