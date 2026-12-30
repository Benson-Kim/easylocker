"""A role with the platform is given by two people

Revision ID: 0031
Revises: 0030
"""

import sqlalchemy as sa
from alembic import op

from app.shared.table_access import allow_insert_update

revision = "0031"
down_revision = "0030"
branch_labels = None
depends_on = None

MOMENT = sa.DateTime(timezone=True)
REQUESTS = "staff_request"
PEOPLE = {"requested_by": "user", "decided_by": "user", "member_id": "organisation_member"}


def upgrade() -> None:
    op.create_table(
        REQUESTS,
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organisation_id", sa.Uuid(), nullable=False),
        sa.Column("full_name", sa.Text(), nullable=True),
        sa.Column("phone", sa.Text(), nullable=True),
        sa.Column("member_id", sa.Uuid(), nullable=True),
        sa.Column("member_version", sa.Integer(), nullable=True),
        sa.Column("role", sa.Text(), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("requested_by", sa.Uuid(), nullable=True),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column("expires_at", MOMENT, nullable=False),
        sa.Column("decided_by", sa.Uuid(), nullable=True),
        sa.Column("decided_at", MOMENT, nullable=True),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("created_at", MOMENT, nullable=False),
        sa.Column("updated_at", MOMENT, nullable=False),
        sa.CheckConstraint(
            "status IN ('open', 'approved', 'declined', 'lapsed', 'alone', 'emergency')",
            name=op.f("ck_staff_request_status"),
        ),
        sa.CheckConstraint("reason <> ''", name=op.f("ck_staff_request_reason")),
        sa.CheckConstraint(
            "(full_name IS NULL) = (phone IS NULL)"
            " AND (phone IS NULL) = (member_version IS NOT NULL)"
            " AND (member_version IS NULL OR member_id IS NOT NULL)",
            name=op.f("ck_staff_request_about_one_person"),
        ),
        sa.CheckConstraint(
            "(status IN ('approved', 'declined')) = (decided_by IS NOT NULL)"
            " AND (decided_by IS NULL) = (decided_at IS NULL)",
            name=op.f("ck_staff_request_decided"),
        ),
        sa.CheckConstraint(
            "status <> 'approved' OR decided_by <> requested_by",
            name=op.f("ck_staff_request_two_people"),
        ),
        sa.CheckConstraint(
            "(status = 'emergency') = (requested_by IS NULL)", name=op.f("ck_staff_request_asked")
        ),
        sa.CheckConstraint(
            "status <> 'approved' OR member_id IS NOT NULL", name=op.f("ck_staff_request_given")
        ),
        sa.ForeignKeyConstraint(
            ["organisation_id"],
            ["organisation.id"],
            name=op.f("fk_staff_request_organisation_id_organisation"),
        ),
        sa.ForeignKeyConstraint(["role"], ["role.key"], name=op.f("fk_staff_request_role_role")),
        *(
            sa.ForeignKeyConstraint(
                [column], [f"{table}.id"], name=op.f(f"fk_staff_request_{column}_{table}")
            )
            for column, table in PEOPLE.items()
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_staff_request")),
    )
    op.create_index(
        "uq_staff_request_open",
        REQUESTS,
        ["organisation_id", sa.text("coalesce(phone, member_id::text)")],
        unique=True,
        postgresql_where=sa.text("status = 'open'"),
    )
    op.create_index(
        op.f("ix_staff_request_organisation_id_created_at_id"),
        REQUESTS,
        ["organisation_id", "created_at", "id"],
    )
    op.create_index(op.f("ix_staff_request_member_id"), REQUESTS, ["member_id"])
    allow_insert_update(REQUESTS)


def downgrade() -> None:
    op.drop_table(REQUESTS)
