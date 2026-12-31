import logging

from fastapi import APIRouter
from sqlalchemy.exc import SQLAlchemyError

from app import __version__
from app.api.dependencies import SessionDep
from app.core.errors import DatabaseUnavailableError
from app.schemas.errors import error_responses
from app.schemas.health import HealthResponse
from app.services import import_repository

logger = logging.getLogger(__name__)
router = APIRouter(tags=["Health"])


@router.get(
    "/health",
    summary="Check the application's health",
    responses=error_responses({503: "The database cannot be reached."}),
)
def read_health(session: SessionDep) -> HealthResponse:
    """Confirm that the API is running and can query its database."""
    try:
        import_repository.check_connection(session)
    except SQLAlchemyError as exc:
        logger.error("Health check failed (%s)", type(exc).__name__)
        raise DatabaseUnavailableError("The database is not available.") from exc
    return HealthResponse(status="ok", database="ok", version=__version__)
