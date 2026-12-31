"""CSV parsing and row validation."""

import pytest

from app.core.errors import (
    AppError,
    DuplicateColumnsError,
    EmptyFileError,
    InvalidCsvError,
    MissingColumnsError,
    UnsupportedFileTypeError,
)
from app.models import Severity, TicketStatus
from app.services.csv_processing import (
    ParsedCsv,
    clean_filename,
    ensure_csv_filename,
    parse_csv,
)

HEADER = "Ticket ID,Severity,Pending hours,Status"


def parse(*rows: str, header: str = HEADER) -> ParsedCsv:
    return parse_csv("\n".join([header, *rows]).encode("utf-8"))


def only_rejection(result: ParsedCsv) -> str:
    assert result.tickets == []
    assert len(result.rejected) == 1
    return result.rejected[0].message


class TestValidRows:
    def test_sample_file_is_accepted_in_full(self, sample_csv: bytes) -> None:
        result = parse_csv(sample_csv)

        assert [ticket.ticket_id for ticket in result.tickets] == [
            "T001", "T002", "T003", "T004", "T005", "T006",
        ]
        assert result.rejected == []

    def test_values_are_trimmed_and_choices_ignore_case(self) -> None:
        ticket = parse("  T1 , hIGH ,  5.5 , OPEN ").tickets[0]

        assert ticket.ticket_id == "T1"
        assert ticket.severity is Severity.HIGH
        assert ticket.pending_hours == 5.5
        assert ticket.status is TicketStatus.OPEN

    @pytest.mark.parametrize(
        ("text", "expected"),
        [("0", 0), ("-0", 0), ("+7", 7), ("47.99", 47.99), (".5", 0.5), ("3.", 3), ("1e2", 100)],
    )
    def test_number_formats(self, text: str, expected: float) -> None:
        assert parse(f"T1,Low,{text},Open").tickets[0].pending_hours == expected

    def test_quoted_values_may_contain_commas_and_line_breaks(self) -> None:
        result = parse('"T1, urgent",Low,5,Open,"two\nlines"', "T2,Low,5,Open,x", header=f"{HEADER},Notes")

        assert [ticket.ticket_id for ticket in result.tickets] == ["T1, urgent", "T2"]
        assert [ticket.row_number for ticket in result.tickets] == [2, 3]


class TestHeaders:
    def test_case_whitespace_order_and_extra_columns_are_ignored(self) -> None:
        result = parse(
            "Ana,Open,5,T1,High", header="Agent, STATUS ,pending HOURS,ticket id,  Severity"
        )

        assert result.tickets[0].ticket_id == "T1"
        assert result.tickets[0].severity is Severity.HIGH

    def test_missing_columns_are_named(self) -> None:
        with pytest.raises(MissingColumnsError) as error:
            parse("T1,5", header="Ticket ID,Pending hours")

        assert error.value.message.startswith("Missing required columns: Severity, Status.")
        assert error.value.details == {"missing_columns": ["Severity", "Status"]}

    def test_file_without_a_header_row_is_reported_as_missing_columns(self) -> None:
        with pytest.raises(MissingColumnsError):
            parse_csv(b"T001,Low,5,Open\nT002,High,2,Open\n")

    def test_wrong_separator_gets_a_hint(self) -> None:
        with pytest.raises(MissingColumnsError, match="Separate the columns with commas"):
            parse("T1;Low;5;Open", header=HEADER.replace(",", ";"))

    def test_repeated_required_column_is_ambiguous(self) -> None:
        with pytest.raises(DuplicateColumnsError, match="repeats the column Status"):
            parse("T1,Low,5,Open,Closed", header=f"{HEADER},status")


class TestRejectedRows:
    @pytest.mark.parametrize(
        ("row", "message"),
        [
            (",Low,5,Open", "Ticket ID is missing."),
            ("   ,Low,5,Open", "Ticket ID is missing."),
            ("T1,,5,Open", "Severity is missing."),
            ("T1,Low,,Open", "Pending hours is missing."),
            ("T1,Low,5,", "Status is missing."),
            ("T1,Low,5", "Status is missing."),
            ("T1,Urgent,5,Open", "Severity 'Urgent' is not supported. Use Low, Medium or High."),
            ("T1,Low,5,Pending", "Status 'Pending' is not supported. Use Open or Closed."),
            ("T1,Low,soon,Open", "Pending hours 'soon' is not a number."),
            ("T1,Low,1_000,Open", "Pending hours '1_000' is not a number."),
            ("T1,Low,٣,Open", "Pending hours '٣' is not a number."),
            ('T1,Low,"1,000",Open', "Pending hours '1,000' is not a number."),
            ("T1,Low,-5,Open", "Pending hours cannot be negative (-5)."),
            ("T1,Low,-0.01,Open", "Pending hours cannot be negative (-0.01)."),
        ],
    )
    def test_reason_is_specific(self, row: str, message: str) -> None:
        assert only_rejection(parse(row)) == message

    @pytest.mark.parametrize("value", ["NaN", "nan", "inf", "-inf", "Infinity", "+INF", "1e999"])
    def test_non_finite_hours(self, value: str) -> None:
        message = only_rejection(parse(f"T1,Low,{value},Open"))

        assert message == f"Pending hours must be a finite number, not '{value}'."

    def test_ticket_id_length(self) -> None:
        result = parse(f"{'a' * 200},Low,5,Open", f"{'b' * 201},Low,5,Open")

        assert len(result.tickets) == 1
        assert [row.message for row in result.rejected] == [
            "Ticket ID is longer than 200 characters."
        ]

    def test_every_problem_in_a_row_is_reported(self) -> None:
        message = only_rejection(parse(",Urgent,-1,Pending"))

        for reason in ("Ticket ID is missing", "Severity 'Urgent'", "negative", "Status 'Pending'"):
            assert reason in message

    def test_ticket_id_is_kept_when_available(self) -> None:
        result = parse("T1,Low,-5,Open", ",Low,5,Open")

        assert [row.ticket_id for row in result.rejected] == ["T1", None]

    def test_row_with_more_values_than_the_header(self) -> None:
        assert "The row has 5 values but the header has 4 columns." in only_rejection(
            parse("T1,Low,1,500,Open")
        )

    def test_trailing_empty_values_are_harmless(self) -> None:
        assert len(parse("T1,Low,5,Open,,").tickets) == 1

    def test_long_values_are_shortened_in_messages(self) -> None:
        assert len(only_rejection(parse(f"T1,{'x' * 5000},5,Open"))) < 120


class TestDuplicates:
    def test_first_occurrence_wins(self) -> None:
        result = parse("T1,Low,5,Open", "T1,High,9,Open", "T1,Low,1,Closed")

        assert [(ticket.ticket_id, ticket.pending_hours) for ticket in result.tickets] == [("T1", 5)]
        assert [row.message for row in result.rejected] == [
            "Duplicate Ticket ID: 'T1' was already accepted from row 2."
        ] * 2

    def test_ids_are_compared_trimmed_and_ignoring_case(self) -> None:
        result = parse("Abc,Low,5,Open", " aBC ,Low,5,Open")

        assert len(result.tickets) == 1
        assert result.rejected[0].ticket_id == "aBC"

    def test_invalid_row_does_not_reserve_its_id(self) -> None:
        result = parse("T1,Low,-5,Open", "T1,Low,5,Open", "T1,Low,6,Open")

        assert [ticket.row_number for ticket in result.tickets] == [3]
        assert [row.row_number for row in result.rejected] == [2, 4]

    def test_invalid_repeat_reports_its_own_problem(self) -> None:
        result = parse("T1,Low,5,Open", "T1,Low,abc,Open")

        assert result.rejected[0].message == "Pending hours 'abc' is not a number."


class TestWholeFile:
    def test_valid_rows_survive_invalid_ones(self) -> None:
        result = parse("T1,Low,5,Open", "T2,Nope,5,Open", "T3,High,1,Open")

        assert [ticket.ticket_id for ticket in result.tickets] == ["T1", "T3"]
        assert [row.row_number for row in result.rejected] == [3]

    def test_blank_rows_are_ignored_but_still_numbered(self) -> None:
        result = parse("", "T1,Low,5,Open", "  ,, ,", ",,,", "T2,Low,-1,Open", "")

        assert [ticket.row_number for ticket in result.tickets] == [3]
        assert [row.row_number for row in result.rejected] == [6]

    @pytest.mark.parametrize("line_ending", ["\n", "\r\n", "\r"])
    def test_line_endings(self, line_ending: str) -> None:
        content = line_ending.join([HEADER, "T1,Low,5,Open", "T2,Low,6,Open"])

        assert len(parse_csv(content.encode()).tickets) == 2

    def test_utf8_with_byte_order_mark(self) -> None:
        content = f"{HEADER}\nTélé-1,Low,5,Open\n".encode("utf-8-sig")

        assert parse_csv(content).tickets[0].ticket_id == "Télé-1"

    @pytest.mark.parametrize("content", [b"", b"  \r\n\n ", b"\xef\xbb\xbf", b"\xef\xbb\xbf\r\n", b",,,\n,,,"])
    def test_empty_file(self, content: bytes) -> None:
        with pytest.raises(EmptyFileError, match="The file is empty"):
            parse_csv(content)

    def test_header_without_tickets(self) -> None:
        with pytest.raises(EmptyFileError, match="no ticket rows"):
            parse("", ",,,")

    @pytest.mark.parametrize(
        "content",
        [
            pytest.param(b"PK\x03\x04\xff\xfe\x00", id="binary"),
            pytest.param(HEADER.encode("utf-16"), id="utf-16"),
            pytest.param(f"{HEADER}\nT\0,Low,5,Open".encode(), id="null byte"),
            pytest.param(f'{HEADER}\n"T1,Low,5,Open\nT2,Low,5,Open'.encode(), id="unclosed quote"),
            pytest.param(f'{HEADER}\n"T1"x,Low,5,Open'.encode(), id="text after quote"),
        ],
    )
    def test_invalid_csv(self, content: bytes) -> None:
        with pytest.raises(InvalidCsvError):
            parse_csv(content)

    def test_oversized_field_is_an_invalid_csv_error(self) -> None:
        with pytest.raises(AppError):
            parse(f"{'x' * 200_000},Low,5,Open")


class TestFilenames:
    @pytest.mark.parametrize(
        ("filename", "expected"),
        [
            ("tickets.csv", "tickets.csv"),
            ("../../etc/passwd.csv", "passwd.csv"),
            ("C:\\Users\\me\\tickets.csv", "tickets.csv"),
            ("bad\r\nname\x00.csv", "badname.csv"),
            (None, ""),
        ],
    )
    def test_clean_filename(self, filename: str | None, expected: str) -> None:
        assert clean_filename(filename) == expected

    def test_long_filename_keeps_its_extension(self) -> None:
        cleaned = clean_filename("a" * 500 + ".csv")

        assert len(cleaned) == 255
        assert cleaned.endswith(".csv")

    @pytest.mark.parametrize("filename", ["tickets.xlsx", "tickets.csv.exe", "tickets", ""])
    def test_other_file_types_are_refused(self, filename: str) -> None:
        with pytest.raises(UnsupportedFileTypeError):
            ensure_csv_filename(filename)

    def test_extension_ignores_case(self) -> None:
        ensure_csv_filename("TICKETS.CSV")
