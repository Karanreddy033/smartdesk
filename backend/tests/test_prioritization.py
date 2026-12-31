"""The business rules, tested without a database, web server or CSV file."""

import random

import pytest

from app.models import Priority, Severity, TicketStatus
from app.services.prioritization import PrioritizedTicket, assign_priority, prioritized_list

LOW, MEDIUM, HIGH = Severity.LOW, Severity.MEDIUM, Severity.HIGH
OPEN, CLOSED = TicketStatus.OPEN, TicketStatus.CLOSED


def make_ticket(
    ticket_id: str,
    hours: float,
    severity: Severity = LOW,
    status: TicketStatus = OPEN,
) -> PrioritizedTicket:
    priority = assign_priority(severity, hours, status)
    return PrioritizedTicket(ticket_id, severity, hours, status, priority, row_number=2)


@pytest.mark.parametrize(
    ("severity", "hours", "expected"),
    [
        pytest.param(HIGH, 2, Priority.HIGH, id="high severity, 2 hours"),
        pytest.param(HIGH, 0, Priority.HIGH, id="high severity, just opened"),
        pytest.param(HIGH, 30, Priority.HIGH, id="high severity in the medium range"),
        pytest.param(LOW, 52, Priority.HIGH, id="low severity, 52 hours"),
        pytest.param(LOW, 48, Priority.HIGH, id="low severity, exactly 48 hours"),
        pytest.param(MEDIUM, 48, Priority.HIGH, id="medium severity, exactly 48 hours"),
        pytest.param(MEDIUM, 47.99, Priority.MEDIUM, id="medium severity, 47.99 hours"),
        pytest.param(LOW, 47.999, Priority.MEDIUM, id="low severity, just under 48 hours"),
        pytest.param(MEDIUM, 30, Priority.MEDIUM, id="medium severity, 30 hours"),
        pytest.param(LOW, 24, Priority.MEDIUM, id="low severity, exactly 24 hours"),
        pytest.param(MEDIUM, 24, Priority.MEDIUM, id="medium severity, exactly 24 hours"),
        pytest.param(MEDIUM, 23.99, Priority.LOW, id="medium severity, 23.99 hours"),
        pytest.param(MEDIUM, 12, Priority.LOW, id="medium severity, 12 hours"),
        pytest.param(LOW, 0, Priority.LOW, id="low severity, just opened"),
    ],
)
def test_open_ticket_priority(severity: Severity, hours: float, expected: Priority) -> None:
    assert assign_priority(severity, hours, OPEN) is expected


@pytest.mark.parametrize("severity", list(Severity))
@pytest.mark.parametrize("hours", [0, 24, 48, 500])
def test_closed_ticket_has_no_priority(severity: Severity, hours: float) -> None:
    assert assign_priority(severity, hours, CLOSED) is None


def test_closed_tickets_are_left_out_of_the_list() -> None:
    tickets = [make_ticket("T1", 90, HIGH, CLOSED), make_ticket("T2", 1)]

    assert [ticket.ticket_id for ticket in prioritized_list(tickets)] == ["T2"]


def test_order_is_priority_then_longest_pending() -> None:
    tickets = [
        make_ticket("low-short", 1),
        make_ticket("medium-short", 25),
        make_ticket("high-short", 3, HIGH),
        make_ticket("low-long", 23),
        make_ticket("high-long", 60),
        make_ticket("medium-long", 40),
    ]

    assert [ticket.ticket_id for ticket in prioritized_list(tickets)] == [
        "high-long",
        "high-short",
        "medium-long",
        "medium-short",
        "low-long",
        "low-short",
    ]


def test_equal_hours_are_ordered_by_ticket_id_ignoring_case() -> None:
    tickets = [make_ticket(ticket_id, 5) for ticket_id in ("b2", "C1", "A3", "a1")]

    assert [ticket.ticket_id for ticket in prioritized_list(tickets)] == ["a1", "A3", "b2", "C1"]


def test_order_does_not_depend_on_input_order() -> None:
    tickets = [
        make_ticket(f"T{number:03}", hours=number % 60, severity=list(Severity)[number % 3])
        for number in range(200)
    ]
    expected = prioritized_list(tickets)
    shuffled = tickets.copy()
    random.Random(7).shuffle(shuffled)

    assert prioritized_list(shuffled) == expected
