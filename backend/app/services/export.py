"""Write prioritized tickets back out as CSV."""

import csv
import io
from collections.abc import Iterable

from app.services.csv_processing import REQUIRED_COLUMNS
from app.services.prioritization import PrioritizedTicket

EXPORT_COLUMNS = (*REQUIRED_COLUMNS, "Assigned priority")

# Spreadsheets run a cell that starts with one of these as a formula.
_FORMULA_PREFIXES = ("=", "+", "-", "@")


def export_csv(tickets: Iterable[PrioritizedTicket]) -> bytes:
    """Return the tickets as UTF-8 CSV, keeping the order they are given in."""
    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer)
    writer.writerow(EXPORT_COLUMNS)
    writer.writerows(
        (
            _neutralize_formula(ticket.ticket_id),
            ticket.severity,
            _format_hours(ticket.pending_hours),
            ticket.status,
            ticket.priority or "",
        )
        for ticket in tickets
    )
    # The byte order mark makes Excel read non-English Ticket IDs correctly.
    return buffer.getvalue().encode("utf-8-sig")


def _neutralize_formula(value: str) -> str:
    """Prefix risky text with an apostrophe so a spreadsheet shows it as text."""
    return f"'{value}" if value.startswith(_FORMULA_PREFIXES) else value


def _format_hours(hours: float) -> str:
    """Write 52.0 as ``52`` and leave fractional values exactly as stored."""
    return repr(hours).removesuffix(".0")
