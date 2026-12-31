from typing import Annotated

from fastapi import APIRouter, File, Path, Response, UploadFile, status

from app.api.dependencies import SessionDep, SettingsDep
from app.schemas.errors import error_responses
from app.schemas.imports import ImportListItem, ImportResponse
from app.services import import_repository, import_service
from app.services.export import export_csv

router = APIRouter(prefix="/imports", tags=["Imports"])

# The upper bound is the largest value of a PostgreSQL integer column.
ImportId = Annotated[int, Path(ge=1, le=2**31 - 1, description="ID returned by the import.")]


# These routes are plain functions, not coroutines, so FastAPI runs them on worker
# threads and a large file does not hold up other requests.
@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    summary="Import a CSV file",
    responses=error_responses(
        {
            400: "The file is empty or is not valid CSV.",
            413: "The file is larger than the upload limit.",
            415: "The file is not a CSV file.",
            422: "Required columns are missing or repeated, or no file was sent.",
        }
    ),
)
def create_import(
    session: SessionDep,
    settings: SettingsDep,
    response: Response,
    file: Annotated[UploadFile, File(description="CSV file with the four required columns.")],
) -> ImportResponse:
    """Validate a CSV file, prioritize its Open tickets and store the result.

    Invalid rows do not fail the request. They are returned in `validation_errors`
    while the valid rows are imported.
    """
    result = import_service.create_import(
        session,
        filename=file.filename,
        content=file.file.read(),
        max_bytes=settings.max_upload_bytes,
    )
    response.headers["Location"] = f"/api/imports/{result.record.id}"
    return ImportResponse.from_result(result)


@router.get("", summary="List previous imports")
def list_imports(session: SessionDep) -> list[ImportListItem]:
    """Return every import with its totals, newest first."""
    return [ImportListItem.from_record(record) for record in import_repository.list_imports(session)]


@router.get(
    "/{import_id}",
    summary="Get one import",
    responses=error_responses({404: "The import does not exist."}),
)
def read_import(import_id: ImportId, session: SessionDep) -> ImportResponse:
    """Return an import's totals, prioritized tickets and rejected rows."""
    return ImportResponse.from_result(import_service.get_import(session, import_id))


@router.get(
    "/{import_id}/export",
    summary="Download prioritized tickets as CSV",
    response_class=Response,
    responses={
        200: {"content": {"text/csv": {}}, "description": "Prioritized Open tickets."},
        **error_responses({404: "The import does not exist."}),
    },
)
def export_import(import_id: ImportId, session: SessionDep) -> Response:
    """Return the Open tickets in priority order as a CSV download."""
    tickets = import_service.get_prioritized_tickets(session, import_id)
    filename = f"smartdesk-import-{import_id}-prioritized.csv"
    return Response(
        export_csv(tickets),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
