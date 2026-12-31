"""Settings, especially the mistakes that must stop a production deployment."""

from secrets import token_hex

import pytest
from pydantic import ValidationError

from app.core.config import BACKEND_DIR, Settings

PASSWORD = token_hex(16)
POSTGRES_URL = f"postgresql://user:{PASSWORD}@db.example:5432/smartdesk"
PRODUCTION = {
    "APP_ENV": "production",
    "DATABASE_URL": POSTGRES_URL,
    "CORS_ORIGINS": "https://smartdesk.example",
}


@pytest.fixture(autouse=True)
def clean_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in ("APP_ENV", "DATABASE_URL", "CORS_ORIGINS", "MAX_UPLOAD_SIZE_MB", "LOG_LEVEL"):
        monkeypatch.delenv(name, raising=False)


def load(monkeypatch: pytest.MonkeyPatch, **environment: str) -> Settings:
    for name, value in environment.items():
        monkeypatch.setenv(name, value)
    return Settings(_env_file=None)


def test_development_uses_the_local_sqlite_file(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = load(monkeypatch, DATABASE_URL="")  # empty counts as not set

    assert settings.sqlalchemy_url.get_backend_name() == "sqlite"
    assert settings.sqlalchemy_url.database == str(BACKEND_DIR / "data" / "smartdesk.db")


@pytest.mark.parametrize("scheme", ["postgresql", "postgres"])
def test_postgresql_urls_use_the_psycopg_driver(
    monkeypatch: pytest.MonkeyPatch, scheme: str
) -> None:
    url = load(monkeypatch, DATABASE_URL=f"{scheme}://user:{PASSWORD}@db:5432/app").sqlalchemy_url

    assert url.drivername == "postgresql+psycopg"
    assert (url.username, url.password, url.host, url.port, url.database) == (
        "user", PASSWORD, "db", 5432, "app",
    )


def test_cors_origins_are_a_comma_separated_list(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = load(monkeypatch, CORS_ORIGINS="http://a.test, https://b.test/ ,")

    assert settings.cors_origins == ["http://a.test", "https://b.test"]


def test_valid_production_settings(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = load(monkeypatch, **PRODUCTION)

    assert settings.is_production
    assert settings.cors_origins == ["https://smartdesk.example"]


def test_production_without_cors_origins_allows_no_website(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    assert load(monkeypatch, **{**PRODUCTION, "CORS_ORIGINS": ""}).cors_origins == []


@pytest.mark.parametrize(
    ("name", "value", "reason"),
    [
        ("DATABASE_URL", "", "needs a PostgreSQL DATABASE_URL"),
        ("DATABASE_URL", "sqlite:///./data/smartdesk.db", "needs a PostgreSQL DATABASE_URL"),
        ("DATABASE_URL", f"mysql://user:{PASSWORD}@db/app", "must start with sqlite:// or postgresql://"),
        ("DATABASE_URL", f"user:{PASSWORD}@db/app", "not a valid database URL"),
        ("CORS_ORIGINS", "http://smartdesk.example", "needs CORS_ORIGINS set to https://"),
        ("CORS_ORIGINS", "*", "exact origins"),
        ("CORS_ORIGINS", "https://*.example", "wildcard"),
        ("CORS_ORIGINS", "https://smartdesk.example/app", "exact origins"),
        ("CORS_ORIGINS", "smartdesk.example", "exact origins"),
        ("CORS_ORIGINS", "https://user@smartdesk.example", "exact origins"),
        ("CORS_ORIGINS", "https://bad site.example", "exact origins"),
        ("CORS_ORIGINS", "https://smartdesk.example:0", "invalid port"),
        ("DATABASE_URL", f"postgresql://user:{PASSWORD}@db:bad/app", "not a valid database URL"),
    ],
)
def test_unsafe_production_settings_are_refused(
    monkeypatch: pytest.MonkeyPatch, name: str, value: str, reason: str
) -> None:
    with pytest.raises(ValidationError, match=reason) as error:
        load(monkeypatch, **{**PRODUCTION, name: value})

    assert PASSWORD not in str(error.value)


def test_database_password_is_not_printed(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = load(monkeypatch, **PRODUCTION)

    assert PASSWORD not in f"{settings!r} {settings.sqlalchemy_url}"
