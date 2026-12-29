"""Exact positions lie beside the signed events, so that they can be deleted

Revision ID: 0037
Revises: 0036
"""

import sqlalchemy as sa
from alembic import op

from app.shared.table_access import allow_insert_delete

revision = "0037"
down_revision = "0036"
branch_labels = None
depends_on = None

POSITIONS = "event_position"
MOMENT = sa.DateTime(timezone=True)


def upgrade() -> None:
    op.create_table(
        POSITIONS,
        sa.Column("device_event_id", sa.Uuid(), nullable=False),
        sa.Column("lat_e7", sa.Integer(), nullable=False),
        sa.Column("lon_e7", sa.Integer(), nullable=False),
        sa.Column("accuracy_m", sa.BigInteger(), nullable=False),
        sa.Column("salt", sa.LargeBinary(), nullable=True),
        sa.Column("received_at", MOMENT, nullable=False),
        sa.CheckConstraint("octet_length(salt) = 16", name=op.f(f"ck_{POSITIONS}_salt")),
        sa.ForeignKeyConstraint(
            ["device_event_id"],
            ["device_event.id"],
            name=op.f(f"fk_{POSITIONS}_device_event_id_device_event"),
        ),
        sa.PrimaryKeyConstraint("device_event_id", name=op.f(f"pk_{POSITIONS}")),
    )
    op.create_index(op.f(f"ix_{POSITIONS}_received_at"), POSITIONS, ["received_at"])
    allow_insert_delete(POSITIONS)


def downgrade() -> None:
    """The exact positions are lost. The events prove themselves without them."""
    op.drop_table(POSITIONS)
