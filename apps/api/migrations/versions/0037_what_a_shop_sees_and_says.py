"""The shelf of a parcel, and what the people of a shop say about one

Revision ID: 0037
Revises: 0036
"""

import sqlalchemy as sa
from alembic import op

from app.shared.table_access import allow_insert_update, make_append_only

revision = "0037"
down_revision = "0036"
branch_labels = None
depends_on = None

MOMENT = sa.DateTime(timezone=True)
TASKS, SHELF, REPORT = "custody_exception", "shelf", "counter_report"
KINDS = (
    "'not_holder', 'grant_reused', 'bad_grant', 'revoked_device', 'device_not_active',"
    " 'wrong_device', 'after_terminal', 'wrong_state', 'bad_time', 'quarantined', 'unconfirmed',"
    " 'contents_unknown', 'sequence_gap', 'missing_events', 'put_back', 'collected_after_cancel',"
    " 'code_locked', 'standing_still', 'phone_on_hold', 'left_with_parcels', 'rider_silent',"
    " 'released_in_fault', 'message_not_delivered'"
)
ONE_TASK = "'code_locked', 'standing_still', 'message_not_delivered'"
NEW_KINDS = "'not_found_at_shop', 'shop_problem'"
ONE_TASK_INDEX = "uq_custody_exception_one_task"


def _allow_kinds(kinds: str, one_task: str) -> None:
    op.drop_constraint(op.f("ck_custody_exception_kind"), TASKS, type_="check")
    op.create_check_constraint(op.f("ck_custody_exception_kind"), TASKS, f"kind IN ({kinds})")
    op.drop_index(ONE_TASK_INDEX, table_name=TASKS)
    op.create_index(
        ONE_TASK_INDEX,
        TASKS,
        ["parcel_id", "kind"],
        unique=True,
        postgresql_where=sa.text(f"status <> 'resolved' AND kind IN ({one_task})"),
    )


def _belongs_to(table: str, *owners: tuple[str, str]) -> list[sa.ForeignKeyConstraint]:
    return [
        sa.ForeignKeyConstraint([column], [f"{owner}.id"], name=op.f(f"fk_{table}_{column}_{owner}"))
        for column, owner in owners
    ]


def upgrade() -> None:
    _allow_kinds(f"{KINDS}, {NEW_KINDS}", f"{ONE_TASK}, {NEW_KINDS}")
    op.create_index(
        op.f("ix_parcel_drop_off_location_id"),
        "parcel",
        ["drop_off_location_id"],
        postgresql_where=sa.text("status IN ('BOOKED', 'READY')"),
    )
    op.create_table(
        SHELF,
        sa.Column("parcel_id", sa.Uuid(), nullable=False),
        sa.Column("location_id", sa.Uuid(), nullable=False),
        sa.Column("stay_id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.Text(), nullable=True),
        sa.Column("put_by", sa.Uuid(), nullable=False),
        sa.Column("put_at", MOMENT, nullable=False),
        sa.CheckConstraint("name <> '' AND length(name) <= 24", name=op.f("ck_shelf_name")),
        *_belongs_to(
            SHELF,
            ("parcel_id", "parcel"),
            ("location_id", "location"),
            ("stay_id", "custody_event"),
            ("put_by", "user"),
        ),
        sa.PrimaryKeyConstraint("parcel_id", name=op.f("pk_shelf")),
    )
    op.create_index(op.f("ix_shelf_location_id"), SHELF, ["location_id"])
    allow_insert_update(SHELF)
    op.create_table(
        REPORT,
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("number", sa.Text(), nullable=False),
        sa.Column("exception_id", sa.Uuid(), nullable=False),
        sa.Column("parcel_id", sa.Uuid(), nullable=False),
        sa.Column("location_id", sa.Uuid(), nullable=False),
        sa.Column("what", sa.Text(), nullable=False),
        sa.Column("words", sa.Text(), nullable=True),
        sa.Column("said_by", sa.Uuid(), nullable=False),
        sa.Column("created_at", MOMENT, nullable=False),
        sa.CheckConstraint(
            "what IN ('NOT_FOUND', 'NOT_ORDERED', 'EMPTY', 'DAMAGED')",
            name=op.f("ck_counter_report_what"),
        ),
        sa.CheckConstraint("words <> ''", name=op.f("ck_counter_report_words")),
        *_belongs_to(
            REPORT,
            ("exception_id", TASKS),
            ("parcel_id", "parcel"),
            ("location_id", "location"),
            ("said_by", "user"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_counter_report")),
    )
    for columns in (("number",), ("exception_id",), ("parcel_id",), ("created_at", "id")):
        op.create_index(op.f(f"ix_{REPORT}_{'_'.join(columns)}"), REPORT, list(columns))
    make_append_only(REPORT)


def downgrade() -> None:
    """What shops said is lost, and so are staff's tasks about it."""
    op.drop_table(REPORT)
    op.drop_table(SHELF)
    op.drop_index(op.f("ix_parcel_drop_off_location_id"), table_name="parcel")
    op.execute(f"DELETE FROM {TASKS} WHERE kind IN ({NEW_KINDS})")
    _allow_kinds(KINDS, ONE_TASK)
