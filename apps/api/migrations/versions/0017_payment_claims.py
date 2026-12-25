"""An event of a device can be about a parcel without being a hand-off

Revision ID: 0017
Revises: 0016
"""

from alembic import op

revision = "0017"
down_revision = "0016"
branch_labels = None
depends_on = None

TABLE = "device_event_outcome"
CHECK = "ck_device_event_outcome_names_parcel"


def _replace(rule: str) -> None:
    op.drop_constraint(op.f(CHECK), TABLE, type_="check")
    op.create_check_constraint(op.f(CHECK), TABLE, rule)


def upgrade() -> None:
    _replace("parcel_id IS NOT NULL OR (handover_id IS NULL AND applied_state <> 'pending')")


def downgrade() -> None:
    op.execute(
        f"UPDATE {TABLE} SET parcel_id = NULL, applied_state = 'applied',"
        " applied_at = coalesce(applied_at, now())"
        " WHERE parcel_id IS NOT NULL AND handover_id IS NULL"
    )
    _replace(
        "num_nonnulls(parcel_id, handover_id) IN (0, 2)"
        " AND (applied_state <> 'pending' OR parcel_id IS NOT NULL)"
    )
