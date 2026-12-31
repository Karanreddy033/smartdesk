"""Shared fixtures.

Tests use a temporary SQLite database. Set TEST_DATABASE_URL to run the same tests
against PostgreSQL. Everything in that database is deleted, so its name must
contain "test".
"""

import os
from collections.abc import Callable, Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from httpx2 import Response
from sqlalchemy import create_engine, make_url, text

from app.core.config import Settings
from app.main import create_app

SAMPLE_DATA_DIR = Path(__file__).resolve().parents[2] / "sample_data"

Upload = Callable[..., Response]


@pytest.fixture
def database_url(tmp_path: Path) -> str:
    """The address of an empty database."""
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        return f"sqlite:///{(tmp_path / 'test.db').as_posix()}"

    if "test" not in (make_url(url).database or ""):
        pytest.exit("TEST_DATABASE_URL must name a database that contains 'test'.")
    engine = create_engine(make_url(url).set(drivername="postgresql+psycopg"))
    with engine.begin() as connection:
        connection.execute(text("DROP SCHEMA public CASCADE"))
        connection.execute(text("CREATE SCHEMA public"))
    engine.dispose()
    return url


@pytest.fixture
def settings(database_url: str) -> Settings:
    """Settings that ignore any local .env file and use a throwaway database."""
    return Settings(
        _env_file=None,
        app_env="development",
        database_url=database_url,
        cors_origins=["http://localhost:5173"],
        max_upload_size_mb=5,
    )


@pytest.fixture
def client(settings: Settings) -> Iterator[TestClient]:
    with TestClient(create_app(settings), raise_server_exceptions=False) as test_client:
        yield test_client


@pytest.fixture
def upload(client: TestClient) -> Upload:
    def send(
        content: str | bytes, filename: str = "tickets.csv", content_type: str = "text/csv"
    ) -> Response:
        body = content.encode("utf-8") if isinstance(content, str) else content
        return client.post("/api/imports", files={"file": (filename, body, content_type)})

    return send


@pytest.fixture
def sample_csv() -> bytes:
    return (SAMPLE_DATA_DIR / "sample_tickets.csv").read_bytes()
