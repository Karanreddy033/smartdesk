"""SQLAlchemy engine, sessions and schema upgrades for SQLite and PostgreSQL."""

from collections.abc import Iterator
from pathlib import Path
from typing import Any

from alembic import command
from alembic.config import Config
from fastapi import Request
from sqlalchemy import URL, Engine, create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session

from app.core.config import BACKEND_DIR

_CONNECT_TIMEOUT_SECONDS = 5


class Base(DeclarativeBase):
    pass


def create_database_engine(url: URL) -> Engine:
    if url.get_backend_name() == "sqlite":
        return _create_sqlite_engine(url)
    return create_engine(
        url,
        # Managed databases restart for maintenance. Testing a pooled connection
        # before use replaces a dead one instead of failing the request.
        pool_pre_ping=True,
        hide_parameters=True,
        connect_args={"connect_timeout": _CONNECT_TIMEOUT_SECONDS},
    )


def _create_sqlite_engine(url: URL) -> Engine:
    if url.database and url.database != ":memory:":
        Path(url.database).parent.mkdir(parents=True, exist_ok=True)
    engine = create_engine(
        url,
        # FastAPI may open and use a session on different worker threads. Each
        # request still has its own session, so connections are never shared.
        connect_args={"check_same_thread": False},
    )

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection: Any, _: Any) -> None:
        # SQLite ignores foreign keys unless each connection turns them on.
        connection.execute("PRAGMA foreign_keys = ON")

    return engine


def upgrade_database(engine: Engine) -> None:
    """Apply every pending migration. Existing records are kept."""
    config = Config(BACKEND_DIR / "alembic.ini")
    with engine.begin() as connection:
        config.attributes["connection"] = connection
        command.upgrade(config, "head")


def get_session(request: Request) -> Iterator[Session]:
    """FastAPI dependency: one session per request."""
    with request.app.state.session_factory() as session:
        yield session
