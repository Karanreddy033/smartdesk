"""Alembic migrations: they must match the models and never lose records."""

from collections.abc import Iterator

import pytest
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.migration import MigrationContext
from fastapi.testclient import TestClient
from sqlalchemy import Engine, inspect, text

from app.core.config import BACKEND_DIR, Settings
from app.database import Base, create_database_engine, upgrade_database
from app.main import create_app


@pytest.fixture
def engine(settings: Settings) -> Iterator[Engine]:
    engine = create_database_engine(settings.sqlalchemy_url)
    yield engine
    engine.dispose()


def current_revision(engine: Engine) -> str | None:
    with engine.connect() as connection:
        return MigrationContext.configure(connection).get_current_revision()


def test_migrations_produce_the_schema_the_models_describe(engine: Engine) -> None:
    upgrade_database(engine)

    with engine.connect() as connection:
        assert compare_metadata(MigrationContext.configure(connection), Base.metadata) == []


def test_upgrading_again_changes_nothing(engine: Engine) -> None:
    upgrade_database(engine)
    revision = current_revision(engine)

    upgrade_database(engine)

    assert current_revision(engine) == revision


def test_migrations_can_be_reversed(engine: Engine) -> None:
    upgrade_database(engine)
    config = Config(BACKEND_DIR / "alembic.ini")

    with engine.begin() as connection:
        config.attributes["connection"] = connection
        command.downgrade(config, "base")

    assert set(inspect(engine).get_table_names()) <= {"alembic_version"}


def test_incomplete_legacy_database_is_not_stamped(engine: Engine) -> None:
    with engine.begin() as connection:
        connection.execute(text("CREATE TABLE imports (id INTEGER PRIMARY KEY)"))
        connection.execute(text("INSERT INTO imports (id) VALUES (42)"))

    with pytest.raises(RuntimeError, match="Incomplete SmartDesk schema"):
        upgrade_database(engine)

    assert current_revision(engine) is None
    with engine.connect() as connection:
        assert connection.scalar(text("SELECT id FROM imports")) == 42


def test_database_from_before_alembic_keeps_its_records(
    engine: Engine, settings: Settings, sample_csv: bytes
) -> None:
    with TestClient(create_app(settings)) as client:
        created = client.post("/api/imports", files={"file": ("t.csv", sample_csv)}).json()
    with engine.begin() as connection:
        connection.execute(text("DROP TABLE alembic_version"))
    assert current_revision(engine) is None

    with TestClient(create_app(settings)) as client:
        assert client.get(f"/api/imports/{created['import_id']}").json() == created

    assert current_revision(engine) is not None
