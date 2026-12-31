from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, ForeignKey, Index, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.enums import Priority, Severity, TicketStatus
from app.models.types import enum_column

if TYPE_CHECKING:
    from app.models.import_record import ImportRecord


class Ticket(Base):
    """A valid ticket accepted from an import."""

    __tablename__ = "tickets"
    __table_args__ = (
        UniqueConstraint("import_id", "ticket_id", name="uq_tickets_import_ticket"),
        Index("ix_tickets_import_status", "import_id", "status"),
        CheckConstraint("pending_hours >= 0", name="ck_tickets_pending_hours"),
        CheckConstraint(
            "(status = 'Closed') = (priority IS NULL)", name="ck_tickets_only_open_have_priority"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    import_id: Mapped[int] = mapped_column(ForeignKey("imports.id", ondelete="CASCADE"))
    ticket_id: Mapped[str] = mapped_column(String)
    severity: Mapped[Severity] = mapped_column(enum_column(Severity, "severity"))
    pending_hours: Mapped[float]
    status: Mapped[TicketStatus] = mapped_column(enum_column(TicketStatus, "ticket_status"))
    priority: Mapped[Priority | None] = mapped_column(enum_column(Priority, "priority"))
    row_number: Mapped[int]

    import_record: Mapped[ImportRecord] = relationship(back_populates="tickets")
