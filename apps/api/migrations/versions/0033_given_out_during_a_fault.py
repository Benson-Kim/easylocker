"""When a location was in fault, and tasks about what it gave out then

Revision ID: 0033
Revises: 0032
"""

import sqlalchemy as sa
from alembic import op

revision = "0033"
down_revision = "0032"
branch_labels = None
depends_on = None

MOMENT = sa.DateTime(timezone=True)
OUTAGES, TASKS = "location_outage", "custody_exception"
KINDS = (
    "'not_holder', 'grant_reused', 'bad_grant', 'revoked_device', 'device_not_active',"
    " 'wrong_device', 'after_terminal', 'wrong_state', 'bad_time', 'quarantined', 'unconfirmed',"
    " 'contents_unknown', 'sequence_gap', 'missing_events', 'put_back', 'collected_after_cancel',"
    " 'code_locked', 'standing_still', 'phone_on_hold', 'left_with_parcels', 'rider_silent'"
)
NEW_KIND = "'released_in_fault'"


def _allow_kinds(kinds: str) -> None:
    op.drop_constraint(op.f("ck_custody_exception_kind"), TASKS, type_="check")
    op.create_check_constraint(op.f("ck_custody_exception_kind"), TASKS, f"kind IN ({kinds})")


def upgrade() -> None:
    op.add_column(OUTAGES, sa.Column("fault_from", MOMENT, nullable=True))
    op.add_column(OUTAGES, sa.Column("fault_until", MOMENT, nullable=True))
    op.create_check_constraint(
        op.f("ck_location_outage_fault"), OUTAGES, "fault_until >= fault_from"
    )
    op.execute(
        "UPDATE location_outage SET fault_from = location_outage.started_at FROM location"
        " WHERE location.id = location_outage.location_id AND location.status = 'fault'"
        " AND location_outage.ended_at IS NULL"
    )
    _allow_kinds(f"{KINDS}, {NEW_KIND}")


def downgrade() -> None:
    op.execute(sa.text(f"DELETE FROM {TASKS} WHERE kind = {NEW_KIND}"))
    _allow_kinds(KINDS)
    op.drop_constraint(op.f("ck_location_outage_fault"), OUTAGES, type_="check")
    op.drop_column(OUTAGES, "fault_until")
    op.drop_column(OUTAGES, "fault_from")
