"""Every database query SmartDesk runs."""

from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import insert, select
from sqlalchemy.orm import Session

from app.models import ImportRecord, Ticket, TicketStatus, ValidationError
from app.services.csv_processing import RejectedRow
from app.services.prioritization import PrioritizedTicket


def save_import(
    session: Session,
    *,
    filename: str,
    imported_at: datetime,
    summary: dict[str, int],
    tickets: Sequence[PrioritizedTicket],
    rejected: Sequence[RejectedRow],
) -> ImportRecord:
    """Store an import in one transaction, so a failure never leaves half of it."""
    record = ImportRecord(filename=filename, imported_at=imported_at, **summary)
    session.add(record)
    session.flush()  # assigns record.id

    # Bulk inserts keep files with tens of thousands of rows fast.
    if tickets:
        session.execute(
            insert(Ticket),
            [
                {
                    "import_id": record.id,
                    "ticket_id": ticket.ticket_id,
                    "severity": ticket.severity,
                    "pending_hours": ticket.pending_hours,
                    "status": ticket.status,
                    "priority": ticket.priority,
                    "row_number": ticket.row_number,
                }
                for ticket in tickets
            ],
            # Closed tickets have no priority. By default SQLAlchemy leaves empty
            # values out, and then starts a new statement whenever Open and Closed
            # rows alternate. Sending them keeps the whole file in one batch.
            execution_options={"render_nulls": True},
        )
    if rejected:
        session.execute(
            insert(ValidationError),
            [
                {
                    "import_id": record.id,
                    "row_number": row.row_number,
                    "ticket_id": row.ticket_id,
                    "message": row.message,
                }
                for row in rejected
            ],
        )
    session.commit()
    return record


def list_imports(session: Session) -> Sequence[ImportRecord]:
    """Return every import, newest first."""
    newest_first = select(ImportRecord).order_by(
        ImportRecord.imported_at.desc(), ImportRecord.id.desc()
    )
    return session.scalars(newest_first).all()


def find_import(session: Session, import_id: int) -> ImportRecord | None:
    return session.get(ImportRecord, import_id)


def find_open_tickets(session: Session, import_id: int) -> list[PrioritizedTicket]:
    # Selecting columns instead of Ticket objects avoids ORM overhead per row.
    rows = session.execute(
        select(
            Ticket.ticket_id,
            Ticket.severity,
            Ticket.pending_hours,
            Ticket.status,
            Ticket.priority,
            Ticket.row_number,
        ).where(Ticket.import_id == import_id, Ticket.status == TicketStatus.OPEN)
    )
    return [PrioritizedTicket(*row) for row in rows]


def find_rejected_rows(session: Session, import_id: int) -> list[RejectedRow]:
    rows = session.execute(
        select(ValidationError.row_number, ValidationError.ticket_id, ValidationError.message)
        .where(ValidationError.import_id == import_id)
        .order_by(ValidationError.row_number)
    )
    return [RejectedRow(*row) for row in rows]


def check_connection(session: Session) -> None:
    # Test access to the migrated schema without reading or returning any ticket data.
    session.execute(
        select(ImportRecord.id)
        .outerjoin(Ticket, Ticket.import_id == ImportRecord.id)
        .outerjoin(ValidationError, ValidationError.import_id == ImportRecord.id)
        .limit(0)
    )
