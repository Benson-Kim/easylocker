"""Steps that two people agree to

Revision ID: 0013
Revises: 0012
"""

import sqlalchemy as sa
from alembic import op

from app.shared.table_access import allow_insert_update

revision = "0013"
down_revision = "0012"
branch_labels = None
depends_on = None

MOMENT = sa.DateTime(timezone=True)


def upgrade() -> None:
    op.create_table(
        "approval",
        sa.Column("kind", sa.Text(), nullable=False),
        sa.Column("subject_id", sa.Uuid(), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("requested_by", sa.Uuid(), nullable=False),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column("expires_at", MOMENT, nullable=False),
        sa.Column("decided_by", sa.Uuid(), nullable=True),
        sa.Column("decided_at", MOMENT, nullable=True),
        sa.Column("used_at", MOMENT, nullable=True),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("updated_at", MOMENT, nullable=False),
        sa.Column("created_at", MOMENT, nullable=False),
        sa.CheckConstraint("kind IN ('extra_code')", name=op.f("ck_approval_kind")),
        sa.CheckConstraint(
            "status IN ('open', 'approved', 'declined', 'lapsed', 'used')",
            name=op.f("ck_approval_status"),
        ),
        sa.CheckConstraint("reason <> ''", name=op.f("ck_approval_reason")),
        sa.CheckConstraint(
            "(status IN ('approved', 'declined', 'used')) = (decided_by IS NOT NULL)"
            " AND (decided_by IS NULL) = (decided_at IS NULL)"
            " AND (status = 'used') = (used_at IS NOT NULL)",
            name=op.f("ck_approval_decided"),
        ),
        sa.CheckConstraint(
            "status NOT IN ('approved', 'used') OR decided_by <> requested_by",
            name=op.f("ck_approval_two_people"),
        ),
        sa.ForeignKeyConstraint(
            ["requested_by"], ["user.id"], name=op.f("fk_approval_requested_by_user")
        ),
        sa.ForeignKeyConstraint(
            ["decided_by"], ["user.id"], name=op.f("fk_approval_decided_by_user")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_approval")),
    )
    op.create_index(
        "uq_approval_open",
        "approval",
        ["kind", "subject_id"],
        unique=True,
        postgresql_where=sa.text("status = 'open'"),
    )
    op.create_index(op.f("ix_approval_kind_created_at_id"), "approval", ["kind", "created_at", "id"])
    allow_insert_update("approval")


def downgrade() -> None:
    op.drop_table("approval")
