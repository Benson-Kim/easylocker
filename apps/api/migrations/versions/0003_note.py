"""Throwaway note table that exercises the kernel

Revision ID: 0003
Revises: 0002
"""
import sqlalchemy as sa
from alembic import op

from app.shared.table_access import allow_read_write

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None

MOMENT = sa.DateTime(timezone=True)


def upgrade() -> None:
    op.create_table(
        "note",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organisation_id", sa.Uuid(), nullable=False),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("created_at", MOMENT, nullable=False),
        sa.Column("updated_at", MOMENT, nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_note"),
        sa.CheckConstraint("status IN ('active', 'archived')", name=op.f("ck_note_status")),
    )
    op.create_index(
        "ix_note_organisation_id_created_at_id", "note", ["organisation_id", "created_at", "id"]
    )
    allow_read_write("note")


def downgrade() -> None:
    op.drop_table("note")
