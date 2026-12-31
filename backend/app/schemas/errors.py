from typing import Any

from pydantic import BaseModel, Field


class ErrorDetail(BaseModel):
    code: str = Field(description="Stable identifier for programs.", examples=["missing_columns"])
    message: str = Field(
        description="Explanation that can be shown to the user.",
        examples=["Missing required column: Severity."],
    )
    details: Any | None = Field(default=None, description="Extra context, when there is any.")


class ErrorResponse(BaseModel):
    """The body of every error the API returns."""

    error: ErrorDetail


def error_responses(descriptions: dict[int, str]) -> dict[int | str, dict[str, Any]]:
    """Document error statuses on a route."""
    return {
        status: {"model": ErrorResponse, "description": description}
        for status, description in descriptions.items()
    }
