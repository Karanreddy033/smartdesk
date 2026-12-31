from datetime import datetime
from typing import Self

from pydantic import BaseModel, ConfigDict, Field

from app.models import ImportRecord, Priority, Severity, TicketStatus
from app.services.import_service import ImportResult


class SummaryResponse(BaseModel):
    """Ticket totals. Priority counts cover Open tickets only."""

    model_config = ConfigDict(from_attributes=True)

    total_valid_tickets: int
    open_tickets: int
    closed_tickets: int
    high_priority_tickets: int
    medium_priority_tickets: int
    low_priority_tickets: int
    rejected_rows: int


class TicketResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    ticket_id: str
    severity: Severity
    pending_hours: float
    status: TicketStatus
    priority: Priority
    row_number: int = Field(description="Row in the uploaded CSV, counting the header as row 1.")


class RejectedRowResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    row_number: int = Field(description="Row in the uploaded CSV, counting the header as row 1.")
    ticket_id: str | None
    message: str


class ImportListItem(BaseModel):
    """An import as it appears in the history."""

    import_id: int
    filename: str
    imported_at: datetime
    summary: SummaryResponse

    @classmethod
    def from_record(cls, record: ImportRecord) -> Self:
        return cls(
            import_id=record.id,
            filename=record.filename,
            imported_at=record.imported_at,
            summary=SummaryResponse.model_validate(record),
        )


class ImportResponse(ImportListItem):
    """The complete result of one import."""

    tickets: list[TicketResponse] = Field(
        description="Open tickets, already in the order they should be handled."
    )
    validation_errors: list[RejectedRowResponse]

    @classmethod
    def from_result(cls, result: ImportResult) -> Self:
        return cls(
            import_id=result.record.id,
            filename=result.record.filename,
            imported_at=result.record.imported_at,
            summary=SummaryResponse.model_validate(result.record),
            tickets=[TicketResponse.model_validate(ticket) for ticket in result.tickets],
            validation_errors=[
                RejectedRowResponse.model_validate(row) for row in result.rejected
            ],
        )
