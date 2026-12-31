"""Initial schema: imports, tickets and validation errors

Revision ID: 0001
Revises:
Created: 2026-12-31
"""

import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "imports",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("filename", sa.String(length=255), nullable=False),
        sa.Column("imported_at", sa.DateTime(), nullable=False),
        sa.Column("total_valid_tickets", sa.Integer(), nullable=False),
        sa.Column("open_tickets", sa.Integer(), nullable=False),
        sa.Column("closed_tickets", sa.Integer(), nullable=False),
        sa.Column("high_priority_tickets", sa.Integer(), nullable=False),
        sa.Column("medium_priority_tickets", sa.Integer(), nullable=False),
        sa.Column("low_priority_tickets", sa.Integer(), nullable=False),
        sa.Column("rejected_rows", sa.Integer(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_imports_imported_at", "imports", ["imported_at"])

    op.create_table(
        "tickets",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("import_id", sa.Integer(), nullable=False),
        sa.Column("ticket_id", sa.String(), nullable=False),
        sa.Column("severity", _choice("severity", "Low", "Medium", "High"), nullable=False),
        sa.Column("pending_hours", sa.Double(), nullable=False),
        sa.Column("status", _choice("ticket_status", "Open", "Closed"), nullable=False),
        sa.Column("priority", _choice("priority", "High", "Medium", "Low"), nullable=True),
        sa.Column("row_number", sa.Integer(), nullable=False),
        sa.CheckConstraint("pending_hours >= 0", name="ck_tickets_pending_hours"),
        sa.CheckConstraint(
            "(status = 'Closed') = (priority IS NULL)", name="ck_tickets_only_open_have_priority"
        ),
        sa.ForeignKeyConstraint(["import_id"], ["imports.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("import_id", "ticket_id", name="uq_tickets_import_ticket"),
    )
    op.create_index("ix_tickets_import_status", "tickets", ["import_id", "status"])

    op.create_table(
        "validation_errors",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("import_id", sa.Integer(), nullable=False),
        sa.Column("row_number", sa.Integer(), nullable=False),
        sa.Column("ticket_id", sa.String(), nullable=True),
        sa.Column("message", sa.String(), nullable=False),
        sa.ForeignKeyConstraint(["import_id"], ["imports.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_validation_errors_import_id", "validation_errors", ["import_id"])


def downgrade() -> None:
    op.drop_table("validation_errors")
    op.drop_table("tickets")
    op.drop_table("imports")


def _choice(name: str, *values: str) -> sa.Enum:
    """Text limited to the given values by a CHECK constraint, on any database."""
    return sa.Enum(*values, name=name, native_enum=False, create_constraint=True)
