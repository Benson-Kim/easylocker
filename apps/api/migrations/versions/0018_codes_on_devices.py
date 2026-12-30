"""A device can be told to forget a code that still opens, and be sent it again

Revision ID: 0018
Revises: 0017
"""

import sqlalchemy as sa
from alembic import op

revision = "0018"
down_revision = "0017"
branch_labels = None
depends_on = None

ITEM = "grant_batch_item"
UNIQUE = "uq_grant_batch_item_access_grant_id_device_id_action"
HELD = sa.text("action = 'arm' AND forgotten_at IS NULL")
ENDED = "'CANCELLED', 'DAMAGED', 'DELIVERED', 'DISPOSED', 'LOST', 'RETURNED'"


def upgrade() -> None:
    op.add_column(ITEM, sa.Column("forgotten_at", sa.DateTime(timezone=True), nullable=True))
    op.execute(
        f"UPDATE {ITEM} AS armed SET forgotten_at = batch.sent_at"
        f" FROM {ITEM} AS told JOIN grant_batch AS batch ON batch.id = told.grant_batch_id"
        " WHERE armed.action = 'arm' AND told.action = 'revoke'"
        " AND told.access_grant_id = armed.access_grant_id AND told.device_id = armed.device_id"
    )
    op.create_check_constraint(
        op.f("ck_grant_batch_item_forgotten"), ITEM, "forgotten_at IS NULL OR action = 'arm'"
    )
    op.create_index(
        "uq_grant_batch_item_held",
        ITEM,
        ["access_grant_id", "device_id"],
        unique=True,
        postgresql_where=HELD,
    )
    op.create_index("ix_grant_batch_item_held", ITEM, ["device_id"], postgresql_where=HELD)
    op.drop_constraint(op.f(UNIQUE), ITEM, type_="unique")
    op.create_index(
        op.f("ix_parcel_destination_location_id"),
        "parcel",
        ["destination_location_id"],
        postgresql_where=sa.text(f"NOT (status IN ({ENDED}))"),
    )
    op.create_index(
        op.f("ix_parcel_leg_rider_id"),
        "parcel_leg",
        ["rider_id"],
        postgresql_where=sa.text("status IN ('ASSIGNED', 'IN_PROGRESS', 'PLANNED')"),
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_parcel_leg_rider_id"), table_name="parcel_leg")
    op.drop_index(op.f("ix_parcel_destination_location_id"), table_name="parcel")
    op.execute(
        f"DELETE FROM {ITEM} AS earlier"
        f" USING {ITEM} AS later, grant_batch AS sent, grant_batch AS sent_later"
        " WHERE earlier.access_grant_id = later.access_grant_id"
        " AND earlier.device_id = later.device_id AND earlier.action = later.action"
        " AND sent.id = earlier.grant_batch_id AND sent_later.id = later.grant_batch_id"
        " AND sent.sequence < sent_later.sequence"
    )
    op.create_unique_constraint(op.f(UNIQUE), ITEM, ["access_grant_id", "device_id", "action"])
    op.drop_index("ix_grant_batch_item_held", table_name=ITEM)
    op.drop_index("uq_grant_batch_item_held", table_name=ITEM)
    op.drop_constraint(op.f("ck_grant_batch_item_forgotten"), ITEM, type_="check")
    op.drop_column(ITEM, "forgotten_at")
