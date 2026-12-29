"""A refusal is one thing whoever writes it down, and a person can be asked whether it is true

Revision ID: 0040
Revises: 0039
"""

import sqlalchemy as sa
from alembic import op

revision = "0040"
down_revision = "0039"
branch_labels = None
depends_on = None

PARCEL, TASKS = "parcel", "custody_exception"
REASONS = "'NOT_ORDERED', 'DAMAGED', 'CHANGED_MIND'"
KINDS = (
    "'not_holder', 'grant_reused', 'bad_grant', 'revoked_device', 'device_not_active',"
    " 'wrong_device', 'after_terminal', 'wrong_state', 'bad_time', 'quarantined', 'unconfirmed',"
    " 'contents_unknown', 'sequence_gap', 'missing_events', 'put_back', 'collected_after_cancel',"
    " 'code_locked', 'standing_still', 'phone_on_hold', 'left_with_parcels', 'rider_silent',"
    " 'released_in_fault', 'message_not_delivered', 'not_found_at_shop', 'shop_problem'"
)
ONE_TASK = "'code_locked', 'standing_still', 'message_not_delivered', 'not_found_at_shop', 'shop_problem'"
NEW_KIND = "'refusal_in_doubt'"
ONE_TASK_INDEX = "uq_custody_exception_one_task"


def _allow(kinds: str, one_task: str, reasons: str) -> None:
    for table, name, column, values in (
        (TASKS, "ck_custody_exception_kind", "kind", kinds),
        (PARCEL, "ck_parcel_refusal_reason", "refusal_reason", reasons),
    ):
        op.drop_constraint(op.f(name), table, type_="check")
        op.create_check_constraint(op.f(name), table, f"{column} IN ({values})")
    op.drop_index(ONE_TASK_INDEX, table_name=TASKS)
    op.create_index(
        ONE_TASK_INDEX,
        TASKS,
        ["parcel_id", "kind"],
        unique=True,
        postgresql_where=sa.text(f"status <> 'resolved' AND kind IN ({one_task})"),
    )


def upgrade() -> None:
    op.add_column(
        PARCEL,
        sa.Column("refusal_in_doubt", sa.Boolean(), server_default=sa.false(), nullable=False),
    )
    _allow(f"{KINDS}, {NEW_KIND}", f"{ONE_TASK}, {NEW_KIND}", f"{REASONS}, 'NOT_SAID'")


def downgrade() -> None:
    """Refusals in doubt become plain ones without a reason, which nobody sends back by itself."""
    op.execute(
        f"UPDATE {PARCEL} SET refusal_reason = NULL"
        " WHERE refusal_in_doubt OR refusal_reason = 'NOT_SAID'"
    )
    op.execute(f"DELETE FROM {TASKS} WHERE kind = {NEW_KIND}")
    _allow(KINDS, ONE_TASK, REASONS)
    op.drop_column(PARCEL, "refusal_in_doubt")
