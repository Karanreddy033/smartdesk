from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.models.import_record import ImportRecord


class ValidationError(Base):
    """A CSV row that was rejected, with every reason in one message."""

    __tablename__ = "validation_errors"

    id: Mapped[int] = mapped_column(primary_key=True)
    import_id: Mapped[int] = mapped_column(
        ForeignKey("imports.id", ondelete="CASCADE"), index=True
    )
    row_number: Mapped[int]
    ticket_id: Mapped[str | None] = mapped_column(String)
    message: Mapped[str] = mapped_column(String)

    import_record: Mapped[ImportRecord] = relationship(back_populates="validation_errors")
