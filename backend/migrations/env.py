"""Alembic entry point, used by the ``alembic`` command and by the application."""

import logging
from typing import Any, Literal

from alembic import context
from sqlalchemy import Connection, inspect

import app.models  # noqa: F401  (registers the tables on Base.metadata)
from app.core.config import get_settings
from app.database import Base, create_database_engine
from app.models.types import UtcDateTime

# The revision that matches databases created before Alembic was introduced.
BASELINE_REVISION = "0001"


def adopt_existing_tables(connection: Connection) -> None:
    """Record the baseline for a database that already has the tables.

    Early versions of SmartDesk created their tables without Alembic. Creating them
    again would fail, so such a database is marked as being at the baseline and
    keeps all of its records.
    """
    tables = inspect(connection).get_table_names()
    if "imports" in tables and "alembic_version" not in tables:
        if not {"tickets", "validation_errors"}.issubset(tables):
            raise RuntimeError("Incomplete SmartDesk schema. Restore a complete backup before upgrading.")
        context.get_context().stamp(context.script, BASELINE_REVISION)


def render_item(item_type: str, item: Any, _: Any) -> str | Literal[False]:
    """Write custom column types as plain ones, so migrations never import app code."""
    if item_type == "type" and isinstance(item, UtcDateTime):
        return "sa.DateTime()"
    return False


def run_migrations(connection: Connection) -> None:
    context.configure(
        connection=connection,
        target_metadata=Base.metadata,
        render_item=render_item,
        # SQLite can barely alter a table, so Alembic rebuilds it instead.
        render_as_batch=connection.dialect.name == "sqlite",
    )
    adopt_existing_tables(connection)
    with context.begin_transaction():
        context.run_migrations()


def run_from_command_line() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(name)s: %(message)s")
    engine = create_database_engine(get_settings().sqlalchemy_url)
    # One transaction for the whole upgrade: on PostgreSQL, a failed migration
    # leaves the schema exactly as it was.
    with engine.begin() as connection:
        run_migrations(connection)
    engine.dispose()


if context.is_offline_mode():
    raise SystemExit("Offline mode (--sql) is not supported. Run Alembic against a database.")

if (supplied_connection := context.config.attributes.get("connection")) is not None:
    run_migrations(supplied_connection)
else:
    run_from_command_line()
