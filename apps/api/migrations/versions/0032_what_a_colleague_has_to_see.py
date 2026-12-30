"""What somebody else of the platform has to see

Revision ID: 0032
Revises: 0031
"""

import sqlalchemy as sa
from alembic import op

from app.shared.table_access import allow_insert_update

revision = "0032"
down_revision = "0031"
branch_labels = None
depends_on = None

MOMENT = sa.DateTime(timezone=True)
NOTICES = "staff_notice"
PEOPLE = {"person_id": "user", "seen_by": "user", "request_id": "staff_request"}


def upgrade() -> None:
    op.create_table(
        NOTICES,
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("kind", sa.Text(), nullable=False),
        sa.Column("person_id", sa.Uuid(), nullable=False),
        sa.Column("request_id", sa.Uuid(), nullable=True),
        sa.Column("seen_by", sa.Uuid(), nullable=True),
        sa.Column("seen_at", MOMENT, nullable=True),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("created_at", MOMENT, nullable=False),
        sa.Column("updated_at", MOMENT, nullable=False),
        sa.CheckConstraint(
            "kind IN ('emergency_admin', 'first_colleague', 'many_parcels')",
            name=op.f("ck_staff_notice_kind"),
        ),
        sa.CheckConstraint(
            "(seen_by IS NULL) = (seen_at IS NULL)", name=op.f("ck_staff_notice_seen")
        ),
        sa.CheckConstraint("seen_by <> person_id", name=op.f("ck_staff_notice_somebody_else")),
        *(
            sa.ForeignKeyConstraint(
                [column], [f"{table}.id"], name=op.f(f"fk_staff_notice_{column}_{table}")
            )
            for column, table in PEOPLE.items()
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_staff_notice")),
    )
    op.create_index(op.f("ix_staff_notice_created_at_id"), NOTICES, ["created_at", "id"])
    op.create_index(
        "ix_staff_notice_waiting",
        NOTICES,
        ["created_at", "id"],
        postgresql_where=sa.text("seen_at IS NULL"),
    )
    allow_insert_update(NOTICES)
    op.execute(
        "INSERT INTO staff_notice (id, kind, person_id, request_id, version, created_at,"
        " updated_at)"
        " SELECT gen_random_uuid(),"
        " CASE r.status WHEN 'alone' THEN 'first_colleague' ELSE 'emergency_admin' END,"
        " coalesce(r.requested_by, m.user_id), r.id, 1, r.created_at, r.created_at"
        " FROM staff_request r JOIN organisation_member m ON m.id = r.member_id"
        " WHERE r.status IN ('alone', 'emergency')"
    )


def downgrade() -> None:
    op.drop_table(NOTICES)
