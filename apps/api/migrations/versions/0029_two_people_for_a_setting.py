"""Some settings are changed by two people

Revision ID: 0029
Revises: 0028
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

from app.shared.table_access import allow_insert_update

revision = "0029"
down_revision = "0028"
branch_labels = None
depends_on = None

MOMENT = sa.DateTime(timezone=True)
REQUESTS = "setting_request"


def upgrade() -> None:
    op.add_column("setting", sa.Column("approved_by", sa.Uuid(), nullable=True))
    op.create_foreign_key(
        op.f("fk_setting_approved_by_user"), "setting", "user", ["approved_by"], ["id"]
    )
    op.create_check_constraint(
        op.f("ck_setting_two_people"), "setting", "approved_by <> changed_by"
    )
    op.create_table(
        REQUESTS,
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("scope_kind", sa.Text(), nullable=True),
        sa.Column("scope_id", sa.Uuid(), nullable=True),
        sa.Column("value", postgresql.JSONB(), nullable=False),
        sa.Column("setting_revision", sa.Integer(), nullable=False),
        sa.Column("effective_from", MOMENT, nullable=True),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("requested_by", sa.Uuid(), nullable=False),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column("expires_at", MOMENT, nullable=False),
        sa.Column("decided_by", sa.Uuid(), nullable=True),
        sa.Column("decided_at", MOMENT, nullable=True),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("created_at", MOMENT, nullable=False),
        sa.Column("updated_at", MOMENT, nullable=False),
        sa.CheckConstraint(
            "scope_kind IN ('organisation', 'location')", name=op.f("ck_setting_request_scope_kind")
        ),
        sa.CheckConstraint(
            "status IN ('open', 'approved', 'declined', 'lapsed')",
            name=op.f("ck_setting_request_status"),
        ),
        sa.CheckConstraint(
            "(scope_kind IS NULL) = (scope_id IS NULL)",
            name=op.f("ck_setting_request_scope_is_complete"),
        ),
        sa.CheckConstraint("reason <> ''", name=op.f("ck_setting_request_reason")),
        sa.CheckConstraint(
            "(status IN ('approved', 'declined')) = (decided_by IS NOT NULL)"
            " AND (decided_by IS NULL) = (decided_at IS NULL)",
            name=op.f("ck_setting_request_decided"),
        ),
        sa.CheckConstraint(
            "status <> 'approved' OR decided_by <> requested_by",
            name=op.f("ck_setting_request_two_people"),
        ),
        sa.ForeignKeyConstraint(
            ["requested_by"], ["user.id"], name=op.f("fk_setting_request_requested_by_user")
        ),
        sa.ForeignKeyConstraint(
            ["decided_by"], ["user.id"], name=op.f("fk_setting_request_decided_by_user")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_setting_request")),
    )
    op.create_index(
        "uq_setting_request_open",
        REQUESTS,
        ["name", "scope_kind", "scope_id"],
        unique=True,
        postgresql_nulls_not_distinct=True,
        postgresql_where=sa.text("status = 'open'"),
    )
    op.create_index(
        op.f("ix_setting_request_status_created_at_id"), REQUESTS, ["status", "created_at", "id"]
    )
    allow_insert_update(REQUESTS)


def downgrade() -> None:
    op.drop_table(REQUESTS)
    op.drop_constraint(op.f("ck_setting_two_people"), "setting", type_="check")
    op.drop_constraint(op.f("fk_setting_approved_by_user"), "setting", type_="foreignkey")
    op.drop_column("setting", "approved_by")
