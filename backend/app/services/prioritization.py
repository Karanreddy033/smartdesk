"""Ticket prioritization rules.

This module is the only place the rules are defined. It is pure Python with no
database or web dependencies, so it can be read and tested on its own.
"""

from collections.abc import Iterable
from dataclasses import dataclass

from app.models.enums import Priority, Severity, TicketStatus

HIGH_PRIORITY_HOURS = 48
MEDIUM_PRIORITY_HOURS = 24

_PRIORITY_RANK = {Priority.HIGH: 0, Priority.MEDIUM: 1, Priority.LOW: 2}


@dataclass(frozen=True, slots=True)
class PrioritizedTicket:
    """A valid ticket. ``priority`` is ``None`` when the ticket is Closed."""

    ticket_id: str
    severity: Severity
    pending_hours: float
    status: TicketStatus
    priority: Priority | None
    row_number: int


def assign_priority(
    severity: Severity, pending_hours: float, status: TicketStatus
) -> Priority | None:
    """Return the ticket's priority, or ``None`` because only Open tickets have one."""
    if status is not TicketStatus.OPEN:
        return None
    if severity is Severity.HIGH or pending_hours >= HIGH_PRIORITY_HOURS:
        return Priority.HIGH
    if pending_hours >= MEDIUM_PRIORITY_HOURS:
        return Priority.MEDIUM
    return Priority.LOW


def prioritized_list(tickets: Iterable[PrioritizedTicket]) -> list[PrioritizedTicket]:
    """Return the Open tickets in the order they should be handled.

    High, then Medium, then Low; the longest-pending first within each priority;
    then Ticket ID alphabetically so that ties always come out in the same order.
    """
    ranked = [
        (_PRIORITY_RANK[ticket.priority], -ticket.pending_hours, ticket.ticket_id.casefold(), ticket)
        for ticket in tickets
        if ticket.priority is not None
    ]
    ranked.sort(key=lambda entry: entry[:3])
    return [entry[3] for entry in ranked]
