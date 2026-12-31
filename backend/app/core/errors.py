"""Application errors and the handlers that turn them into JSON responses.

Every error leaves the API in the same shape::

    {"error": {"code": "missing_columns", "message": "...", "details": {...}}}
"""

import logging
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError
from starlette.exceptions import HTTPException

logger = logging.getLogger(__name__)

_UNEXPECTED_MESSAGE = "Something went wrong on the server. Please try again."
_HTTP_ERROR_CODES = {
    400: "bad_request",
    404: "not_found",
    405: "method_not_allowed",
    413: "file_too_large",
}


class AppError(Exception):
    """An expected failure whose message is safe to show to the user."""

    status_code = 400
    code = "bad_request"

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.details = details


class EmptyFileError(AppError):
    code = "empty_file"


class InvalidCsvError(AppError):
    code = "invalid_csv"


class FileTooLargeError(AppError):
    status_code = 413
    code = "file_too_large"


class UnsupportedFileTypeError(AppError):
    status_code = 415
    code = "unsupported_file_type"


class DuplicateColumnsError(AppError):
    status_code = 422
    code = "duplicate_columns"


class MissingColumnsError(AppError):
    status_code = 422
    code = "missing_columns"


class DatabaseUnavailableError(AppError):
    status_code = 503
    code = "database_unavailable"


class ImportNotFoundError(AppError):
    status_code = 404
    code = "import_not_found"


def file_too_large_message(max_bytes: int) -> str:
    megabytes = round(max_bytes / (1024 * 1024), 2)
    return f"The file is larger than the {megabytes:g} MB upload limit."


def error_response(
    status_code: int, code: str, message: str, details: Any | None = None
) -> JSONResponse:
    error: dict[str, Any] = {"code": code, "message": message}
    if details is not None:
        error["details"] = details
    return JSONResponse(status_code=status_code, content={"error": error})


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def handle_app_error(_: Request, exc: AppError) -> JSONResponse:
        return error_response(exc.status_code, exc.code, exc.message, exc.details)

    @app.exception_handler(HTTPException)
    async def handle_http_error(_: Request, exc: HTTPException) -> JSONResponse:
        code = _HTTP_ERROR_CODES.get(exc.status_code, "http_error")
        response = error_response(exc.status_code, code, str(exc.detail))
        response.headers.update(exc.headers or {})
        return response

    @app.exception_handler(RequestValidationError)
    async def handle_request_validation(_: Request, exc: RequestValidationError) -> JSONResponse:
        # The rejected input is left out so request contents are never echoed back.
        problems = [
            {"field": ".".join(str(part) for part in error["loc"]), "message": error["msg"]}
            for error in exc.errors()
        ]
        return error_response(422, "invalid_request", "The request is not valid.", problems)

    @app.exception_handler(SQLAlchemyError)
    async def handle_database_error(request: Request, exc: SQLAlchemyError) -> JSONResponse:
        logger.error("Database error on %s %s", request.method, request.url.path, exc_info=exc)
        return error_response(500, "internal_error", _UNEXPECTED_MESSAGE)

    @app.exception_handler(Exception)
    async def handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
        logger.error("Unhandled error on %s %s", request.method, request.url.path, exc_info=exc)
        return error_response(500, "internal_error", _UNEXPECTED_MESSAGE)
