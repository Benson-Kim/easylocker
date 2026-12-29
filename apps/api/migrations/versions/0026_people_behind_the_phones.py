"""Why a phone is on hold, tasks about people, and whom to call when a rider falls silent

Revision ID: 0026
Revises: 0025
"""

import sqlalchemy as sa
from alembic import op

from app.shared.table_access import allow_insert_update

revision = "0026"
down_revision = "0025"
branch_labels = None
depends_on = None

MOMENT = sa.DateTime(timezone=True)
REASONS = (
    "'LOST', 'STOLEN', 'THEFT', 'WRONG_RECORDS', 'COMPLAINT', 'SAFETY', 'OTHER', 'LEFT'"
)
KINDS = (
    "'not_holder', 'grant_reused', 'bad_grant', 'revoked_device', 'device_not_active',"
    " 'wrong_device', 'after_terminal', 'wrong_state', 'bad_time', 'quarantined', 'unconfirmed',"
    " 'contents_unknown', 'sequence_gap', 'missing_events', 'put_back', 'collected_after_cancel',"
    " 'code_locked', 'standing_still'"
)
NEW_KINDS = "'phone_on_hold', 'left_with_parcels', 'rider_silent'"
TASKS, CONTACT = "custody_exception", "emergency_contact"


def _allow_kinds(kinds: str) -> None:
    op.drop_constraint(op.f("ck_custody_exception_kind"), TASKS, type_="check")
    op.create_check_constraint(op.f("ck_custody_exception_kind"), TASKS, f"kind IN ({kinds})")


def upgrade() -> None:
    op.add_column("device", sa.Column("suspended_at", MOMENT, nullable=True))
    op.add_column("device", sa.Column("suspension_reason", sa.Text(), nullable=True))
    op.add_column("device", sa.Column("suspension_note", sa.Text(), nullable=True))
    op.add_column("device", sa.Column("suspended_by", sa.Uuid(), nullable=True))
    op.create_foreign_key(
        op.f("fk_device_suspended_by_user"), "device", "user", ["suspended_by"], ["id"]
    )
    op.create_check_constraint(
        op.f("ck_device_on_hold"), "device", f"suspension_reason IN ({REASONS})"
    )
    op.add_column(TASKS, sa.Column("person_id", sa.Uuid(), nullable=True))
    op.create_foreign_key(
        op.f("fk_custody_exception_person_id_user"), TASKS, "user", ["person_id"], ["id"]
    )
    _allow_kinds(f"{KINDS}, {NEW_KINDS}")
    op.create_index(
        "uq_custody_exception_person_task",
        TASKS,
        ["person_id", "kind", sa.text("coalesce(device_id, person_id)")],
        unique=True,
        postgresql_where=sa.text(f"status <> 'resolved' AND kind IN ({NEW_KINDS})"),
    )
    op.create_table(
        CONTACT,
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.Text(), nullable=True),
        sa.Column("phone", sa.Text(), nullable=True),
        sa.Column("created_at", MOMENT, nullable=False),
        sa.Column("updated_at", MOMENT, nullable=False),
        sa.CheckConstraint(
            "(name IS NULL) = (phone IS NULL)", name=op.f("ck_emergency_contact_complete")
        ),
        sa.CheckConstraint(
            r"phone ~ '^\+[1-9][0-9]{7,14}$'", name=op.f("ck_emergency_contact_phone_e164")
        ),
        sa.ForeignKeyConstraint(
            ["user_id"], ["user.id"], name=op.f("fk_emergency_contact_user_id_user")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_emergency_contact")),
        sa.UniqueConstraint("user_id", name=op.f("uq_emergency_contact_user_id")),
    )
    allow_insert_update(CONTACT)


def downgrade() -> None:
    op.drop_table(CONTACT)
    op.drop_index("uq_custody_exception_person_task", table_name=TASKS)
    op.execute(sa.text(f"DELETE FROM {TASKS} WHERE kind IN ({NEW_KINDS})"))
    _allow_kinds(KINDS)
    op.drop_column(TASKS, "person_id")
    op.drop_constraint(op.f("ck_device_on_hold"), "device", type_="check")
    for column in ("suspended_by", "suspension_note", "suspension_reason", "suspended_at"):
        op.drop_column("device", column)
