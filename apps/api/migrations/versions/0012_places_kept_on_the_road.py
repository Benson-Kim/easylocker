"""A reservation does not run out while a carrier has the parcel

Revision ID: 0012
Revises: 0011
"""

from alembic import op

revision = "0012"
down_revision = "0011"
branch_labels = None
depends_on = None

CHECK = "ck_capacity_hold_only_reservations_expire"


def upgrade() -> None:
    op.drop_constraint(op.f(CHECK), "capacity_hold", type_="check")
    op.create_check_constraint(
        op.f(CHECK), "capacity_hold", "kind = 'reserved' OR expires_at IS NULL"
    )
    op.execute(
        "UPDATE capacity_hold SET expires_at = NULL, updated_at = now() FROM parcel"
        " WHERE parcel.id = capacity_hold.parcel_id AND capacity_hold.kind = 'reserved'"
        " AND capacity_hold.released_at IS NULL"
        " AND parcel.status IN ('IN_TRANSIT', 'AT_HUB', 'OUT_FOR_DELIVERY', 'DISPUTED')"
    )


def downgrade() -> None:
    op.execute(
        "UPDATE capacity_hold SET expires_at = now() + interval '24 hours'"
        " WHERE kind = 'reserved' AND expires_at IS NULL"
    )
    op.drop_constraint(op.f(CHECK), "capacity_hold", type_="check")
    op.create_check_constraint(
        op.f(CHECK), "capacity_hold", "(kind = 'reserved') = (expires_at IS NOT NULL)"
    )
