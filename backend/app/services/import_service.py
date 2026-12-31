"""The import workflow: check the upload, prioritize its tickets, store the result."""

import logging
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.core.errors import FileTooLargeError, ImportNotFoundError, file_too_large_message
from app.models import ImportRecord, Priority, TicketStatus
from app.services import import_repository as repository
from app.services.csv_processing import (
    RejectedRow,
    clean_filename,
    ensure_csv_filename,
    parse_csv,
)
from app.services.prioritization import PrioritizedTicket, assign_priority, prioritized_list

logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class ImportResult:
    record: ImportRecord
    tickets: list[PrioritizedTicket]
    rejected: list[RejectedRow]


def summarize(tickets: Sequence[PrioritizedTicket], rejected_rows: int) -> dict[str, int]:
    """Count tickets. The keys match the summary columns of the imports table."""
    statuses = Counter(ticket.status for ticket in tickets)
    priorities = Counter(ticket.priority for ticket in tickets)
    return {
        "total_valid_tickets": len(tickets),
        "open_tickets": statuses[TicketStatus.OPEN],
        "closed_tickets": statuses[TicketStatus.CLOSED],
        "high_priority_tickets": priorities[Priority.HIGH],
        "medium_priority_tickets": priorities[Priority.MEDIUM],
        "low_priority_tickets": priorities[Priority.LOW],
        "rejected_rows": rejected_rows,
    }


def create_import(
    session: Session, *, filename: str | None, content: bytes, max_bytes: int
) -> ImportResult:
    name = clean_filename(filename)
    ensure_csv_filename(name)
    if len(content) > max_bytes:
        raise FileTooLargeError(file_too_large_message(max_bytes))

    parsed = parse_csv(content)
    tickets = [
        PrioritizedTicket(
            ticket_id=ticket.ticket_id,
            severity=ticket.severity,
            pending_hours=ticket.pending_hours,
            status=ticket.status,
            priority=assign_priority(ticket.severity, ticket.pending_hours, ticket.status),
            row_number=ticket.row_number,
        )
        for ticket in parsed.tickets
    ]
    record = repository.save_import(
        session,
        filename=name,
        imported_at=datetime.now(UTC),
        summary=summarize(tickets, len(parsed.rejected)),
        tickets=tickets,
        rejected=parsed.rejected,
    )
    logger.info(
        "Import %d saved: %d valid tickets, %d rejected rows",
        record.id,
        record.total_valid_tickets,
        record.rejected_rows,
    )
    return ImportResult(record, prioritized_list(tickets), parsed.rejected)


def get_import(session: Session, import_id: int) -> ImportResult:
    record = _require_import(session, import_id)
    return ImportResult(
        record,
        prioritized_list(repository.find_open_tickets(session, import_id)),
        repository.find_rejected_rows(session, import_id),
    )


def get_prioritized_tickets(session: Session, import_id: int) -> list[PrioritizedTicket]:
    _require_import(session, import_id)
    return prioritized_list(repository.find_open_tickets(session, import_id))


def _require_import(session: Session, import_id: int) -> ImportRecord:
    record = repository.find_import(session, import_id)
    if record is None:
        raise ImportNotFoundError(f"Import {import_id} does not exist.")
    return record
