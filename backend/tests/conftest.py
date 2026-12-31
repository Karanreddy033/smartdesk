"""Temporary SQLite files or a private, per-test PostgreSQL schema."""

import os
from collections.abc import Callable, Iterator
from pathlib import Path
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from httpx2 import Response
from sqlalchemy import create_engine, make_url
from sqlalchemy.schema import CreateSchema, DropSchema

from app.core.config import Settings
from app.main import create_app

SAMPLE_DATA_DIR = Path(__file__).resolve().parents[2] / "sample_data"

Upload = Callable[..., Response]


@pytest.fixture
def database_url(tmp_path: Path) -> Iterator[str]:
    """Never reset public or reuse another test's data."""
    value = os.environ.get("TEST_DATABASE_URL")
    if not value:
        yield f"sqlite:///{(tmp_path / 'test.db').as_posix()}"
        return

    url = make_url(value)
    if url.get_backend_name() not in {"postgres", "postgresql"} or not (
        url.database or ""
    ).endswith("_test"):
        pytest.exit("TEST_DATABASE_URL must point to a PostgreSQL database ending in _test.")
    url = url.set(drivername="postgresql+psycopg")
    schema = "smartdesk_test_" + uuid4().hex
    engine = create_engine(url)
    try:
        with engine.begin() as connection:
            connection.execute(CreateSchema(schema))
        try:
            scoped = url.update_query_dict({"options": f"-csearch_path={schema}"})
            yield scoped.render_as_string(hide_password=False)
        finally:
            with engine.begin() as connection:
                connection.execute(DropSchema(schema, cascade=True))
    finally:
        engine.dispose()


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
