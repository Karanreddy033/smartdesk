"""Optional offline transfer of a SmartDesk SQLite snapshot. Never runs at startup."""

import argparse
import sqlite3
from itertools import zip_longest
from pathlib import Path

from sqlalchemy import Connection, Engine, Table, create_engine, func, insert, select
from sqlalchemy.exc import SQLAlchemyError

from app.core.config import get_settings
from app.database import create_database_engine
from app.models import ImportRecord, Ticket, ValidationError

IMPORTS = ImportRecord.__table__
CHILDREN = (Ticket.__table__, ValidationError.__table__)


class HistoryConflict(Exception):
    """A safe, non-sensitive explanation of why nothing could be transferred."""


def _rows(db: Connection, table: Table, parent: int):
    columns = [c for c in table.c if c.name not in {"id", "import_id"}]
    query = select(*columns).where(table.c.import_id == parent).order_by(table.c.row_number, table.c.id)
    return db.execute(query).mappings()


def _transfer(source: Connection, target: Connection, apply: bool) -> tuple[int, int]:
    """Use fresh destination IDs. Compare every stored field before skipping a repeat."""
    pending = skipped = 0
    seen = set()
    for table in CHILDREN:
        orphan = select(table.c.id).where(table.c.import_id.not_in(select(IMPORTS.c.id))).limit(1)
        if source.scalar(orphan) is not None:
            raise HistoryConflict("The source has orphan rows. Check the snapshot.")

    for record in source.execute(select(IMPORTS).order_by(IMPORTS.c.id)).mappings():
        values = dict(record)
        old_id = values.pop("id")
        key = (record.filename, record.imported_at)
        if key in seen:
            raise HistoryConflict("Ambiguous source imports with identical filenames and times.")
        seen.add(key)
        matches = target.execute(
            select(IMPORTS).where(
                IMPORTS.c.filename == record.filename, IMPORTS.c.imported_at == record.imported_at
            ).limit(2)
        ).mappings().all()
        if matches:
            existing = dict(matches[0])
            new_id = existing.pop("id")
            if len(matches) != 1 or existing != values:
                raise HistoryConflict(f"Conflicting metadata for source import {old_id}.")
            skipped += 1
        else:
            pending += 1
            new_id = None
            if apply:
                new_id = target.execute(insert(IMPORTS).values(**values)).inserted_primary_key[0]

        for table, expected in zip(CHILDREN, (record.total_valid_tickets, record.rejected_rows)):
            count = source.scalar(
                select(func.count()).select_from(table).where(table.c.import_id == old_id)
            )
            if count != expected:
                raise HistoryConflict(f"Inconsistent {table.name} count for source import {old_id}.")
            if new_id is None:  # Preview only
                continue
            if not matches:
                for batch in _rows(source, table, old_id).partitions(1000):
                    target.execute(insert(table), [dict(row, import_id=new_id) for row in batch])
            pairs = zip_longest(_rows(source, table, old_id), _rows(target, table, new_id))
            if any(before != after for before, after in pairs):
                raise HistoryConflict(f"Conflicting {table.name} for source import {old_id}.")
    return pending, skipped


def transfer(snapshot: Path, destination: Engine, *, apply: bool = False) -> tuple[int, int]:
    if not snapshot.is_file():
        raise HistoryConflict("Provide a complete SQLite snapshot file.")
    uri = snapshot.resolve().as_uri() + "?mode=ro"
    source = create_engine(
        "sqlite://", creator=lambda: sqlite3.connect(uri, uri=True, autocommit=False)
    )
    try:
        isolated = destination.execution_options(isolation_level="SERIALIZABLE")
        with source.connect() as reader, isolated.begin() as writer:
            return _transfer(reader, writer, apply)
    finally:
        source.dispose()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path)
    parser.add_argument("--apply", action="store_true", help="Commit the verified imports together")
    args = parser.parse_args()
    try:
        url = get_settings().sqlalchemy_url
        if url.get_backend_name() != "postgresql":
            parser.error("Set DATABASE_URL to the migrated PostgreSQL destination.")
        engine = create_database_engine(url)
        try:
            pending, skipped = transfer(args.snapshot, engine, apply=args.apply)
        finally:
            engine.dispose()
    except HistoryConflict as exc:
        parser.error(f"{exc} No changes committed.")
    except (SQLAlchemyError, ValueError, OSError):
        parser.error("Transfer failed. Check the snapshot, database access and Alembic revision.")
    print(f"{'Copied' if args.apply else 'Would copy'} {pending} imports. Already present: {skipped}.")


if __name__ == "__main__":
    main()
