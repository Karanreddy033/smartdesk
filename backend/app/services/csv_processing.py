"""Turn the bytes of an uploaded CSV file into valid tickets and rejected rows.

Problems with the whole file raise an ``AppError``. Problems with a single row
are collected, so one bad row never costs the user the rest of the file.
"""

import csv
import io
import math
import re
from collections.abc import Iterator
from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import PurePosixPath

from app.core.errors import (
    DuplicateColumnsError,
    EmptyFileError,
    InvalidCsvError,
    MissingColumnsError,
    UnsupportedFileTypeError,
)
from app.models.enums import Severity, TicketStatus

TICKET_ID = "Ticket ID"
SEVERITY = "Severity"
PENDING_HOURS = "Pending hours"
STATUS = "Status"
REQUIRED_COLUMNS = (TICKET_ID, SEVERITY, PENDING_HOURS, STATUS)

MAX_FILENAME_LENGTH = 255
# Ticket IDs are indexed, and PostgreSQL refuses index entries over about 2.7 KB.
MAX_TICKET_ID_LENGTH = 200
_MAX_ECHOED_LENGTH = 40
_EMPTY_FILE_MESSAGE = "The file is empty. Add a header row and at least one ticket."

# float() alone is too permissive: it also accepts "1_000" and non-ASCII digits.
_NUMBER = re.compile(r"[+-]?(\d+(\.\d*)?|\.\d+)(e[+-]?\d+)?", re.ASCII | re.IGNORECASE)
_NON_FINITE = re.compile(r"[+-]?(nan|inf|infinity)", re.IGNORECASE)


@dataclass(frozen=True, slots=True)
class ParsedTicket:
    row_number: int
    ticket_id: str
    severity: Severity
    pending_hours: float
    status: TicketStatus


@dataclass(frozen=True, slots=True)
class RejectedRow:
    row_number: int
    ticket_id: str | None
    message: str


@dataclass(slots=True)
class ParsedCsv:
    tickets: list[ParsedTicket] = field(default_factory=list)
    rejected: list[RejectedRow] = field(default_factory=list)


@dataclass(frozen=True, slots=True)
class _Header:
    """Where each required column sits, and how many columns the file has."""

    positions: dict[str, int]
    width: int


class _InvalidValue(Exception):
    """A single field failed validation."""


def clean_filename(filename: str | None) -> str:
    """Reduce a browser-supplied filename to a plain name that is safe to display.

    The name is only ever stored and shown. It is never used as a path.
    """
    name = PurePosixPath((filename or "").replace("\\", "/")).name
    name = "".join(character for character in name if character.isprintable()).strip()
    return name[-MAX_FILENAME_LENGTH:]


def ensure_csv_filename(filename: str) -> None:
    if not filename.lower().endswith(".csv"):
        raise UnsupportedFileTypeError("Only CSV files can be uploaded. Choose a file ending in .csv.")


def parse_csv(content: bytes) -> ParsedCsv:
    """Validate every row of a CSV file.

    Row numbers count from 1 at the top of the file and include the header and
    blank rows, so they match the row numbers a spreadsheet shows.
    """
    rows = _read_rows(_decode(content))

    first_row = next(rows, None)
    if first_row is None:
        raise EmptyFileError(_EMPTY_FILE_MESSAGE)
    header = _read_header(first_row[1])

    result = ParsedCsv()
    accepted_rows: dict[str, int] = {}
    for row_number, row in rows:
        parsed = _parse_row(row_number, row, header, accepted_rows)
        if isinstance(parsed, ParsedTicket):
            accepted_rows[parsed.ticket_id.casefold()] = row_number
            result.tickets.append(parsed)
        else:
            result.rejected.append(parsed)

    if not result.tickets and not result.rejected:
        raise EmptyFileError("The file has column headers but no ticket rows.")
    return result


def _decode(content: bytes) -> str:
    if not content.strip():
        raise EmptyFileError(_EMPTY_FILE_MESSAGE)
    try:
        text = content.decode("utf-8-sig")  # also removes a UTF-8 byte order mark
    except UnicodeDecodeError:
        raise InvalidCsvError(
            "The file is not UTF-8 text. In Excel, save it as 'CSV UTF-8 (Comma delimited)'."
        ) from None
    if "\0" in text:
        raise InvalidCsvError("The file contains binary data, so it is not a valid CSV file.")
    return text


def _read_rows(text: str) -> Iterator[tuple[int, list[str]]]:
    """Yield ``(row number, trimmed values)`` for every row that is not blank."""
    # strict=True reports broken quoting. Without it, a missing closing quote
    # silently merges every following row into a single field.
    reader = csv.reader(io.StringIO(text, newline=""), strict=True)
    try:
        for row_number, row in enumerate(reader, start=1):
            values = [value.strip() for value in row]
            if any(values):
                yield row_number, values
    except csv.Error as exc:
        raise InvalidCsvError(
            f"The file is not valid CSV near line {reader.line_num}. "
            "Check for missing or misplaced quotation marks."
        ) from exc


def _read_header(row: list[str]) -> _Header:
    """Find the required columns, ignoring case. Any other column is ignored."""
    names = [name.casefold() for name in row]

    missing = [column for column in REQUIRED_COLUMNS if column.casefold() not in names]
    if missing:
        message = (
            f"Missing required {_plural('column', missing)}: {', '.join(missing)}. "
            f"The first row must contain {', '.join(REQUIRED_COLUMNS)}."
        )
        if len(row) == 1 and re.search(r"[;\t|]", row[0]):
            message += " Separate the columns with commas."
        raise MissingColumnsError(message, {"missing_columns": missing})

    repeated = [column for column in REQUIRED_COLUMNS if names.count(column.casefold()) > 1]
    if repeated:
        raise DuplicateColumnsError(
            f"The header repeats the {_plural('column', repeated)} {', '.join(repeated)}. "
            "Each required column must appear once.",
            {"duplicate_columns": repeated},
        )

    positions = {column: names.index(column.casefold()) for column in REQUIRED_COLUMNS}
    return _Header(positions, width=len(row))


def _parse_row(
    row_number: int, row: list[str], header: _Header, accepted_rows: dict[str, int]
) -> ParsedTicket | RejectedRow:
    values = {
        column: row[position] if position < len(row) else ""
        for column, position in header.positions.items()
    }
    ticket_id = values[TICKET_ID]
    problems: list[str] = []

    # Values beyond the last header mean a stray comma has shifted the row, so
    # what sits under each column can no longer be trusted.
    if any(row[header.width :]):
        problems.append(
            f"The row has {len(row)} values but the header has {header.width} columns. "
            "Put quotation marks around values that contain commas."
        )

    if not ticket_id:
        problems.append("Ticket ID is missing.")
    elif len(ticket_id) > MAX_TICKET_ID_LENGTH:
        problems.append(f"Ticket ID is longer than {MAX_TICKET_ID_LENGTH} characters.")

    severity = status = pending_hours = None
    try:
        severity = _parse_choice(SEVERITY, values[SEVERITY], Severity)
    except _InvalidValue as exc:
        problems.append(str(exc))
    try:
        pending_hours = _parse_pending_hours(values[PENDING_HOURS])
    except _InvalidValue as exc:
        problems.append(str(exc))
    try:
        status = _parse_choice(STATUS, values[STATUS], TicketStatus)
    except _InvalidValue as exc:
        problems.append(str(exc))

    # Only an otherwise valid row can be a duplicate, and only of an accepted one.
    if not problems and (first_row := accepted_rows.get(ticket_id.casefold())):
        problems.append(
            f"Duplicate Ticket ID: '{_shorten(ticket_id)}' was already accepted from row {first_row}."
        )

    if problems or severity is None or pending_hours is None or status is None:
        return RejectedRow(row_number, ticket_id or None, " ".join(problems))
    return ParsedTicket(row_number, ticket_id, severity, pending_hours, status)


def _parse_choice[Choice: StrEnum](column: str, value: str, choices: type[Choice]) -> Choice:
    if not value:
        raise _InvalidValue(f"{column} is missing.")
    for choice in choices:
        if choice.value.casefold() == value.casefold():
            return choice
    allowed = " or ".join(", ".join(choices).rsplit(", ", 1))
    raise _InvalidValue(f"{column} '{_shorten(value)}' is not supported. Use {allowed}.")


def _parse_pending_hours(value: str) -> float:
    if not value:
        raise _InvalidValue(f"{PENDING_HOURS} is missing.")

    hours = float(value) if _NUMBER.fullmatch(value) else None
    if _NON_FINITE.fullmatch(value) or (hours is not None and not math.isfinite(hours)):
        raise _InvalidValue(f"{PENDING_HOURS} must be a finite number, not '{_shorten(value)}'.")
    if hours is None:
        raise _InvalidValue(f"{PENDING_HOURS} '{_shorten(value)}' is not a number.")
    if hours < 0:
        raise _InvalidValue(f"{PENDING_HOURS} cannot be negative ({_shorten(value)}).")
    return abs(hours)  # turns -0.0 into 0.0


def _shorten(value: str) -> str:
    if len(value) <= _MAX_ECHOED_LENGTH:
        return value
    return f"{value[:_MAX_ECHOED_LENGTH]}…"


def _plural(noun: str, items: list[str]) -> str:
    return noun if len(items) == 1 else f"{noun}s"
