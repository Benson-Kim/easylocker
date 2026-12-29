"""A task is handed to a colleague with a note, and found by who is on it

Revision ID: 0039
Revises: 0038
"""

import sqlalchemy as sa
from alembic import op

from app.shared.table_access import make_append_only

revision = "0039"
down_revision = "0038"
branch_labels = None
depends_on = None

NOTE = "custody_exception_note"
ON_IT = "ix_custody_exception_reviewer_id"


def upgrade() -> None:
    op.create_table(
        NOTE,
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("exception_id", sa.Uuid(), nullable=False),
        sa.Column("kind", sa.Text(), nullable=False),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("written_by", sa.Uuid(), nullable=False),
        sa.Column("to_person", sa.Uuid(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f(f"pk_{NOTE}")),
        sa.ForeignKeyConstraint(
            ["exception_id"],
            ["custody_exception.id"],
            name=op.f(f"fk_{NOTE}_exception_id_custody_exception"),
        ),
        sa.ForeignKeyConstraint(
            ["written_by"], ["user.id"], name=op.f(f"fk_{NOTE}_written_by_user")
        ),
        sa.ForeignKeyConstraint(
            ["to_person"], ["user.id"], name=op.f(f"fk_{NOTE}_to_person_user")
        ),
        sa.CheckConstraint("kind IN ('handed_over', 'put_down')", name=op.f(f"ck_{NOTE}_kind")),
        sa.CheckConstraint(
            "text <> '' AND (to_person IS NOT NULL) = (kind = 'handed_over')",
            name=op.f(f"ck_{NOTE}_filled"),
        ),
    )
    op.create_index(
        op.f(f"ix_{NOTE}_exception_id_created_at_id"), NOTE, ["exception_id", "created_at", "id"]
    )
    make_append_only(NOTE)
    op.create_index(
        op.f(ON_IT),
        "custody_exception",
        ["reviewer_id"],
        postgresql_where=sa.text("status <> 'resolved'"),
    )


def downgrade() -> None:
    op.drop_index(op.f(ON_IT), table_name="custody_exception")
    op.drop_table(NOTE)
