"""Application settings, read from environment variables or ``backend/.env``."""

from functools import lru_cache
from pathlib import Path
from typing import Annotated, Literal, Self
from urllib.parse import urlsplit

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict
from sqlalchemy.engine import URL, make_url
from sqlalchemy.exc import ArgumentError

BACKEND_DIR = Path(__file__).resolve().parents[2]
BYTES_PER_MB = 1024 * 1024


class Settings(BaseSettings):
    """Settings for one running application.

    Mistakes that would lose data or expose the API stop the application at
    startup, where they are easy to notice, instead of surfacing later.
    """

    model_config = SettingsConfigDict(
        env_file=BACKEND_DIR / ".env",
        env_file_encoding="utf-8",
        env_ignore_empty=True,
        extra="ignore",
        validate_default=True,
        # Validation errors are logged, and must not include the database password.
        hide_input_in_errors=True,
    )

    app_env: Literal["development", "production"] = "development"
    database_url: SecretStr = SecretStr("sqlite:///./data/smartdesk.db")
    # NoDecode: accept a plain comma-separated value instead of a JSON array.
    cors_origins: Annotated[list[str], NoDecode] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]
    max_upload_size_mb: float = Field(default=5, gt=0, le=100)
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"

    @field_validator("cors_origins", mode="before")
    @classmethod
    def _split_origins(cls, value: object) -> object:
        if isinstance(value, str):
            return [origin.strip().rstrip("/") for origin in value.split(",") if origin.strip()]
        return value

    @field_validator("cors_origins")
    @classmethod
    def _require_exact_origins(cls, origins: list[str]) -> list[str]:
        for origin in origins:
            parts = urlsplit(origin)
            if parts.scheme not in ("http", "https") or origin != f"{parts.scheme}://{parts.netloc}":
                raise ValueError(
                    "CORS_ORIGINS must list exact origins such as https://example.com, "
                    "without a path or a wildcard"
                )
            if (
                not parts.hostname
                or parts.username is not None
                or any(char.isspace() or char == "\\" for char in origin)
                or not origin.isascii()
            ):
                raise ValueError("CORS_ORIGINS must list exact origins without credentials")
            # Parsing the port also rejects malformed and out-of-range values.
            if parts.port == 0 or parts.netloc.endswith(":"):
                raise ValueError("CORS_ORIGINS has an invalid port")
            if "*" in origin:
                raise ValueError("CORS_ORIGINS must not contain a wildcard")
        return origins

    @field_validator("database_url")
    @classmethod
    def _require_supported_database(cls, value: SecretStr) -> SecretStr:
        try:
            backend = make_url(value.get_secret_value()).get_backend_name()
        except (ArgumentError, ValueError):
            raise ValueError("DATABASE_URL is not a valid database URL") from None
        if backend not in ("sqlite", "postgresql", "postgres"):
            raise ValueError("DATABASE_URL must start with sqlite:// or postgresql://")
        return value

    @model_validator(mode="after")
    def _check_production(self) -> Self:
        if not self.is_production:
            return self
        if self.sqlalchemy_url.get_backend_name() != "postgresql":
            raise ValueError(
                "APP_ENV=production needs a PostgreSQL DATABASE_URL. Hosting platforms delete "
                "local files on every deploy, so a SQLite database would be lost"
            )
        if "cors_origins" not in self.model_fields_set:
            # Render starts the API before it knows the website's address, and restarts
            # it once the address is set. Until then, no website is allowed.
            self.cors_origins = []
        if not all(origin.startswith("https://") for origin in self.cors_origins):
            raise ValueError("APP_ENV=production needs CORS_ORIGINS set to https:// origins")
        return self

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"

    @property
    def sqlalchemy_url(self) -> URL:
        """The database URL in the form SQLAlchemy needs."""
        url = make_url(self.database_url.get_secret_value())
        if url.get_backend_name() == "sqlite":
            # Resolve from the backend folder so that the database does not move when
            # the server is started from a different working directory.
            if url.database and url.database != ":memory:":
                url = url.set(database=str(BACKEND_DIR / url.database))
            return url
        # Hosts hand out postgresql:// or postgres:// URLs. Name the driver explicitly.
        return url.set(drivername="postgresql+psycopg")

    @property
    def max_upload_bytes(self) -> int:
        return int(self.max_upload_size_mb * BYTES_PER_MB)


@lru_cache
def get_settings() -> Settings:
    return Settings()
