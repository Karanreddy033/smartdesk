from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.types import UtcDateTime

if TYPE_CHECKING:
    from app.models.ticket import Ticket
    from app.models.validation_error import ValidationError


class ImportRecord(Base):
    """One uploaded CSV file and the totals calculated from it."""

    __tablename__ = "imports"

    id: Mapped[int] = mapped_column(primary_key=True)
    filename: Mapped[str] = mapped_column(String(255))
    imported_at: Mapped[datetime] = mapped_column(UtcDateTime, index=True)
    total_valid_tickets: Mapped[int]
    open_tickets: Mapped[int]
    closed_tickets: Mapped[int]
    high_priority_tickets: Mapped[int]
    medium_priority_tickets: Mapped[int]
    low_priority_tickets: Mapped[int]
    rejected_rows: Mapped[int]

    tickets: Mapped[list[Ticket]] = relationship(
        back_populates="import_record", cascade="all, delete-orphan", passive_deletes=True
    )
    validation_errors: Mapped[list[ValidationError]] = relationship(
        back_populates="import_record", cascade="all, delete-orphan", passive_deletes=True
    )
