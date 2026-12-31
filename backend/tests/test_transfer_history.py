"""Exercise a real SQLite source against each supported test destination."""

from datetime import datetime
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select, update

from app.core.config import Settings
from app.database import create_database_engine
from app.main import create_app
from app.models import ImportRecord, Ticket
from app.transfer_history import HistoryConflict, transfer
from tests.conftest import SAMPLE_DATA_DIR


@pytest.fixture
def snapshot(tmp_path: Path) -> tuple[Path, list[dict]]:
    file = tmp_path / "old history.db"
    source = Settings(
        _env_file=None, app_env="development", database_url=f"sqlite:///{file.as_posix()}"
    )
    records = []
    with TestClient(create_app(source)) as client:
        for name in ("sample_tickets.csv", "tickets_with_errors.csv"):
            data = (SAMPLE_DATA_DIR / name).read_bytes()
            response = client.post("/api/imports", files={"file": (name, data)})
            assert response.status_code == 201
            records.append(response.json())
    return file, records


def test_append_verify_retry_and_restart(
    snapshot: tuple[Path, list[dict]], settings: Settings, sample_csv: bytes
) -> None:
    path, originals = snapshot
    before = path.read_bytes()
    with TestClient(create_app(settings)) as client:
        local = client.post("/api/imports", files={"file": ("existing.csv", sample_csv)}).json()
        engine = create_database_engine(settings.sqlalchemy_url)
        try:
            assert transfer(path, engine) == (2, 0)
            assert len(client.get("/api/imports").json()) == 1
            assert transfer(path, engine, apply=True) == (2, 0)
            assert transfer(path, engine, apply=True) == (0, 2)
            with engine.connect() as db:
                assert len(db.execute(select(Ticket).where(Ticket.status == "Closed")).all()) == 3
        finally:
            engine.dispose()
    assert path.read_bytes() == before
    with TestClient(create_app(settings)) as restarted:
        imports = restarted.get("/api/imports").json()
        assert len(imports) == 3
        for expected in [local, *originals]:
            item = next(i for i in imports if i["filename"] == expected["filename"])
            new_id = item["import_id"]
            assert restarted.get(f"/api/imports/{new_id}").json() == dict(expected, import_id=new_id)
        following = restarted.post("/api/imports", files={"file": ("next.csv", sample_csv)})
        assert following.status_code == 201
        assert following.json()["import_id"] not in {i["import_id"] for i in imports}


def test_conflicting_rows_roll_back_the_whole_batch(
    snapshot: tuple[Path, list[dict]], settings: Settings, client: TestClient
) -> None:
    path, originals = snapshot
    engine = create_database_engine(settings.sqlalchemy_url)
    try:
        # Seed a conflicting copy of only the second import, so the first must roll back.
        second = originals[1]
        data = (SAMPLE_DATA_DIR / second["filename"]).read_bytes()
        stored = client.post("/api/imports", files={"file": (second["filename"], data)}).json()

        with engine.begin() as db:
            db.execute(update(ImportRecord).values(imported_at=datetime.fromisoformat(second["imported_at"])))
            db.execute(update(Ticket).values(pending_hours=7))
        with pytest.raises(HistoryConflict, match="Conflicting tickets"):
            transfer(path, engine, apply=True)
        assert [r["import_id"] for r in client.get("/api/imports").json()] == [stored["import_id"]]
    finally:
        engine.dispose()
