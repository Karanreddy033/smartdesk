"""The HTTP API, exercised end to end against a temporary SQLite database."""

import csv
import io
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import sessionmaker

from app import __version__
from app.core.config import Settings
from app.main import create_app
from tests.conftest import SAMPLE_DATA_DIR, Upload

HEADER = "Ticket ID,Severity,Pending hours,Status\n"


def assert_error(response, status: int, code: str) -> dict:
    assert response.status_code == status
    error = response.json()["error"]
    assert error["code"] == code
    assert error["message"]
    return error


class TestSampleDataset:
    """The dataset and expected output given in the project brief."""

    def test_summary(self, upload: Upload, sample_csv: bytes) -> None:
        response = upload(sample_csv, "sample_tickets.csv")

        assert response.status_code == 201
        assert response.json()["summary"] == {
            "total_valid_tickets": 6,
            "open_tickets": 5,
            "closed_tickets": 1,
            "high_priority_tickets": 2,
            "medium_priority_tickets": 1,
            "low_priority_tickets": 2,
            "rejected_rows": 0,
        }
        assert response.json()["validation_errors"] == []

    def test_prioritized_tickets(self, upload: Upload, sample_csv: bytes) -> None:
        tickets = upload(sample_csv).json()["tickets"]

        assert [
            (t["ticket_id"], t["severity"], t["pending_hours"], t["status"], t["priority"])
            for t in tickets
        ] == [
            ("T004", "Low", 52, "Open", "High"),
            ("T002", "High", 2, "Open", "High"),
            ("T003", "Medium", 30, "Open", "Medium"),
            ("T006", "Medium", 12, "Open", "Low"),
            ("T001", "Low", 5, "Open", "Low"),
        ]


class TestCreateImport:
    def test_mixed_file_keeps_valid_rows_and_explains_the_rest(self, upload: Upload) -> None:
        content = (SAMPLE_DATA_DIR / "tickets_with_errors.csv").read_bytes()

        body = upload(content).json()

        assert body["summary"] == {
            "total_valid_tickets": 6,
            "open_tickets": 5,
            "closed_tickets": 1,
            "high_priority_tickets": 2,
            "medium_priority_tickets": 1,
            "low_priority_tickets": 2,
            "rejected_rows": 8,
        }
        assert [ticket["ticket_id"] for ticket in body["tickets"]] == [
            "A101", "A100", "A102", "A104", "A110",
        ]
        assert [error["row_number"] for error in body["validation_errors"]] == [
            5, 6, 7, 8, 9, 10, 11, 13,
        ]

    def test_file_with_only_invalid_rows_is_still_recorded(self, upload: Upload) -> None:
        response = upload(HEADER + "T1,Low,-1,Open\n")

        assert response.status_code == 201
        assert response.json()["summary"]["total_valid_tickets"] == 0
        assert response.json()["summary"]["rejected_rows"] == 1

    def test_response_points_to_the_new_import(self, client: TestClient, upload: Upload) -> None:
        response = upload(HEADER + "T1,Low,1,Open\n")

        assert client.get(response.headers["Location"]).json() == response.json()

    def test_browser_mime_type_is_not_trusted(self, upload: Upload, sample_csv: bytes) -> None:
        assert upload(sample_csv, content_type="application/vnd.ms-excel").status_code == 201
        assert_error(upload(b"\x89PNG\xff\x00", content_type="text/csv"), 400, "invalid_csv")

    def test_filename_is_reduced_to_a_plain_name(self, upload: Upload, sample_csv: bytes) -> None:
        assert upload(sample_csv, "../../secret/tickets.csv").json()["filename"] == "tickets.csv"

    def test_unusual_values_are_stored_exactly(self, client: TestClient, upload: Upload) -> None:
        rows = "Télé-✓,Low,47.99,Open\nT2,Low,0.1,Open\nT3,Low,1e300,Open\n"

        created = upload(HEADER + rows).json()

        reopened = client.get(f"/api/imports/{created['import_id']}").json()
        assert [(t["ticket_id"], t["pending_hours"]) for t in reopened["tickets"]] == [
            ("T3", 1e300),
            ("Télé-✓", 47.99),
            ("T2", 0.1),
        ]

    def test_same_ids_in_separate_uploads_are_independent(
        self, upload: Upload, sample_csv: bytes
    ) -> None:
        first, second = upload(sample_csv).json(), upload(sample_csv).json()

        assert first["import_id"] != second["import_id"]
        assert first["summary"] == second["summary"]

    @pytest.mark.parametrize(
        ("content", "filename", "status", "code"),
        [
            (b"", "tickets.csv", 400, "empty_file"),
            (HEADER.encode(), "tickets.csv", 400, "empty_file"),
            (f'{HEADER}"T1,Low'.encode(), "tickets.csv", 400, "invalid_csv"),
            (b"anything", "tickets.xlsx", 415, "unsupported_file_type"),
            (b"Ticket ID,Status\nT1,Open", "tickets.csv", 422, "missing_columns"),
            (b"Ticket ID," + HEADER.encode() + b"1,1,Low,1,Open", "t.csv", 422, "duplicate_columns"),
        ],
    )
    def test_unusable_file_is_refused_and_not_recorded(
        self,
        client: TestClient,
        upload: Upload,
        content: bytes,
        filename: str,
        status: int,
        code: str,
    ) -> None:
        assert_error(upload(content, filename), status, code)
        assert client.get("/api/imports").json() == []

    def test_missing_file_field(self, client: TestClient) -> None:
        error = assert_error(client.post("/api/imports"), 422, "invalid_request")

        assert error["details"][0]["field"] == "body.file"

    def test_summary_matches_a_large_file(self, upload: Upload) -> None:
        severities = ["Low", "Medium", "High"]
        rows = [
            (f"T{number:05}", severities[number % 3], number % 72, "Closed" if number % 5 == 0 else "Open")
            for number in range(5_000)
        ]
        opened = [row for row in rows if row[3] == "Open"]
        high = sum(row[1] == "High" or row[2] >= 48 for row in opened)
        medium = sum(row[1] != "High" and 24 <= row[2] < 48 for row in opened)
        invalid = [f"X{number},Low,-1,Open" for number in range(500)]
        lines = [",".join(map(str, row)) for row in rows]

        body = upload(HEADER + "\n".join(lines + invalid)).json()

        assert body["summary"] == {
            "total_valid_tickets": 5_000,
            "open_tickets": len(opened),
            "closed_tickets": 5_000 - len(opened),
            "high_priority_tickets": high,
            "medium_priority_tickets": medium,
            "low_priority_tickets": len(opened) - high - medium,
            "rejected_rows": 500,
        }
        assert len(body["tickets"]) == len(opened)
        assert len(body["validation_errors"]) == 500


    def test_tickets_are_saved_in_one_batch(self, client: TestClient, upload: Upload) -> None:
        # Alternating statuses once caused a separate statement for almost every row,
        # which made imports several times slower on a networked database.
        inserts: list[str] = []
        engine = client.app.state.session_factory.kw["bind"]
        event.listen(
            engine,
            "before_cursor_execute",
            lambda *args: inserts.append(args[2]) if "INTO tickets" in args[2] else None,
        )
        rows = [f"T{n},Low,1,{'Open' if n % 2 else 'Closed'}" for n in range(100)]

        assert upload(HEADER + "\n".join(rows)).status_code == 201

        assert len(inserts) == 1


class TestUploadSize:
    @pytest.fixture
    def small_limit_client(self, settings: Settings) -> Iterator[TestClient]:
        settings.max_upload_size_mb = 0.01  # 10,485 bytes
        with TestClient(create_app(settings)) as test_client:
            yield test_client

    @pytest.mark.parametrize(
        "size",
        [
            pytest.param(10_486, id="just over, caught after parsing the form"),
            pytest.param(200_000, id="far over, caught from the declared length"),
        ],
    )
    def test_large_file_is_refused(self, small_limit_client: TestClient, size: int) -> None:
        response = small_limit_client.post("/api/imports", files={"file": ("t.csv", b"x" * size)})

        error = assert_error(response, 413, "file_too_large")
        assert error["message"] == "The file is larger than the 0.01 MB upload limit."

    def test_file_at_the_limit_is_accepted(self, small_limit_client: TestClient) -> None:
        content = f"{HEADER}T1,Low,1,Open\n".encode().ljust(10_485, b"\n")

        response = small_limit_client.post("/api/imports", files={"file": ("t.csv", content)})

        assert response.status_code == 201

    def test_body_without_a_declared_length_is_counted(self, small_limit_client: TestClient) -> None:
        def chunks() -> Iterator[bytes]:
            yield b'--b\r\nContent-Disposition: form-data; name="file"; filename="t.csv"\r\n\r\n'
            for _ in range(100):
                yield b"x" * 10_000
            yield b"\r\n--b--\r\n"

        response = small_limit_client.post(
            "/api/imports",
            content=chunks(),
            headers={"Content-Type": "multipart/form-data; boundary=b"},
        )

        assert "content-length" not in response.request.headers
        assert_error(response, 413, "file_too_large")


class TestReadImports:
    def test_history_is_empty_at_first(self, client: TestClient) -> None:
        response = client.get("/api/imports")

        assert response.status_code == 200
        assert response.json() == []

    def test_history_lists_the_newest_first(
        self, client: TestClient, upload: Upload, sample_csv: bytes
    ) -> None:
        upload(sample_csv, "first.csv")
        latest = upload(HEADER + "T1,Low,1,Open\nT2,Low,x,Open\n", "second.csv").json()

        history = client.get("/api/imports").json()

        assert [item["filename"] for item in history] == ["second.csv", "first.csv"]
        assert history[0]["summary"] == latest["summary"]
        assert "tickets" not in history[0]

    def test_import_time_is_utc(self, client: TestClient, upload: Upload, sample_csv: bytes) -> None:
        upload(sample_csv)

        imported_at = datetime.fromisoformat(client.get("/api/imports").json()[0]["imported_at"])

        assert imported_at.utcoffset() == timedelta(0)
        assert abs(datetime.now(UTC) - imported_at) < timedelta(minutes=1)

    def test_reopened_import_is_identical(self, client: TestClient, upload: Upload) -> None:
        created = upload((SAMPLE_DATA_DIR / "tickets_with_errors.csv").read_bytes()).json()

        assert client.get(f"/api/imports/{created['import_id']}").json() == created

    def test_imports_survive_a_restart(self, settings: Settings, sample_csv: bytes) -> None:
        with TestClient(create_app(settings)) as before:
            created = before.post("/api/imports", files={"file": ("t.csv", sample_csv)}).json()
        with TestClient(create_app(settings)) as after:
            assert after.get(f"/api/imports/{created['import_id']}").json() == created

    def test_largest_possible_import_id(self, client: TestClient) -> None:
        assert_error(client.get("/api/imports/2147483647"), 404, "import_not_found")

    @pytest.mark.parametrize("path", ["/api/imports/999", "/api/imports/999/export"])
    def test_unknown_import(self, client: TestClient, path: str) -> None:
        error = assert_error(client.get(path), 404, "import_not_found")

        assert error["message"] == "Import 999 does not exist."

    @pytest.mark.parametrize("import_id", ["abc", "0", "-1", "2147483648", "99999999999999999999"])
    def test_invalid_import_id(self, client: TestClient, import_id: str) -> None:
        assert_error(client.get(f"/api/imports/{import_id}"), 422, "invalid_request")


class TestExport:
    def download(self, client: TestClient, import_id: int) -> list[list[str]]:
        response = client.get(f"/api/imports/{import_id}/export")
        assert response.status_code == 200
        return list(csv.reader(io.StringIO(response.content.decode("utf-8-sig"), newline="")))

    def test_contains_open_tickets_in_priority_order(
        self, client: TestClient, upload: Upload, sample_csv: bytes
    ) -> None:
        import_id = upload(sample_csv).json()["import_id"]

        assert self.download(client, import_id) == [
            ["Ticket ID", "Severity", "Pending hours", "Status", "Assigned priority"],
            ["T004", "Low", "52", "Open", "High"],
            ["T002", "High", "2", "Open", "High"],
            ["T003", "Medium", "30", "Open", "Medium"],
            ["T006", "Medium", "12", "Open", "Low"],
            ["T001", "Low", "5", "Open", "Low"],
        ]

    def test_download_headers(self, client: TestClient, upload: Upload, sample_csv: bytes) -> None:
        import_id = upload(sample_csv).json()["import_id"]

        headers = client.get(f"/api/imports/{import_id}/export").headers

        assert headers["content-type"] == "text/csv; charset=utf-8"
        assert headers["content-disposition"] == (
            f'attachment; filename="smartdesk-import-{import_id}-prioritized.csv"'
        )

    def test_spreadsheet_formulas_are_neutralized(self, client: TestClient, upload: Upload) -> None:
        import_id = upload(HEADER + '"=1+1",Low,1.25,Open\n@cmd,Low,1,Open\n').json()["import_id"]

        rows = self.download(client, import_id)[1:]

        assert [(row[0], row[2]) for row in rows] == [("'=1+1", "1.25"), ("'@cmd", "1")]

    def test_exported_file_can_be_imported_again(
        self, client: TestClient, upload: Upload, sample_csv: bytes
    ) -> None:
        first = upload(sample_csv).json()
        exported = client.get(f"/api/imports/{first['import_id']}/export").content

        second = upload(exported).json()

        assert [ticket["ticket_id"] for ticket in second["tickets"]] == [
            ticket["ticket_id"] for ticket in first["tickets"]
        ]


class TestApplication:
    def test_health(self, client: TestClient) -> None:
        assert client.get("/api/health").json() == {
            "status": "ok",
            "database": "ok",
            "version": __version__,
        }

    def test_api_address_opens_the_documentation(self, client: TestClient) -> None:
        response = client.get("/", follow_redirects=False)

        assert response.status_code == 307
        assert response.headers["location"] == "/docs"

    def test_cors_allows_only_configured_origins(self, client: TestClient) -> None:
        def allowed_origin(origin: str) -> str | None:
            response = client.get("/api/health", headers={"Origin": origin})
            return response.headers.get("access-control-allow-origin")

        assert allowed_origin("http://localhost:5173") == "http://localhost:5173"
        assert allowed_origin("https://evil.example") is None

    def test_unknown_route_uses_the_error_format(self, client: TestClient) -> None:
        assert_error(client.get("/api/nope"), 404, "not_found")
        assert_error(client.delete("/api/imports"), 405, "method_not_allowed")

    def test_health_reports_an_unreachable_database(
        self, client: TestClient, tmp_path: Path
    ) -> None:
        unreachable = create_engine(f"sqlite:///{tmp_path.as_posix()}/missing/folder.db")
        client.app.state.session_factory = sessionmaker(unreachable)

        response = client.get("/api/health")

        assert_error(response, 503, "database_unavailable")
        assert "missing" not in response.text

    def test_database_failure_hides_the_details(
        self, client: TestClient, settings: Settings
    ) -> None:
        engine = create_engine(settings.sqlalchemy_url)
        with engine.begin() as connection:
            connection.execute(text("ALTER TABLE imports RENAME TO broken"))
        engine.dispose()

        response = client.get("/api/imports")

        assert_error(response, 500, "internal_error")
        assert "imports" not in response.text
        assert "sql" not in response.text.lower()
        assert_error(client.get("/api/health"), 503, "database_unavailable")

    def test_failed_save_leaves_nothing_behind(
        self,
        client: TestClient,
        upload: Upload,
        settings: Settings,
    ) -> None:
        engine = create_engine(settings.sqlalchemy_url)
        with engine.begin() as connection:
            connection.execute(text("ALTER TABLE validation_errors RENAME TO broken"))
        engine.dispose()

        assert_error(upload(HEADER + "T1,Low,1,Open\nT2,Low,x,Open\n"), 500, "internal_error")
        assert client.get("/api/imports").json() == []
