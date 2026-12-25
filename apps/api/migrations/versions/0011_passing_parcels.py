"""Parcels that are at a location on their way through

Revision ID: 0011
Revises: 0010
"""

import sqlalchemy as sa
from alembic import op

from app.shared.table_access import allow_insert_update

revision = "0011"
down_revision = "0010"
branch_labels = None
depends_on = None

MOMENT = sa.DateTime(timezone=True)


def upgrade() -> None:
    op.create_table(
        "passing_parcel",
        sa.Column("parcel_id", sa.Uuid(), nullable=False),
        sa.Column("location_id", sa.Uuid(), nullable=False),
        sa.Column("left_at", MOMENT, nullable=True),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("updated_at", MOMENT, nullable=False),
        sa.Column("created_at", MOMENT, nullable=False),
        sa.ForeignKeyConstraint(
            ["location_id"], ["location.id"], name=op.f("fk_passing_parcel_location_id_location")
        ),
        sa.ForeignKeyConstraint(
            ["parcel_id"], ["parcel.id"], name=op.f("fk_passing_parcel_parcel_id_parcel")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_passing_parcel")),
    )
    op.create_index(
        "uq_passing_parcel_parcel_id",
        "passing_parcel",
        ["parcel_id"],
        unique=True,
        postgresql_where=sa.text("left_at IS NULL"),
    )
    op.create_index(
        op.f("ix_passing_parcel_location_id_created_at_id"),
        "passing_parcel",
        ["location_id", "created_at", "id"],
        unique=False,
        postgresql_where=sa.text("left_at IS NULL"),
    )
    allow_insert_update("passing_parcel")
    op.execute(
        "INSERT INTO passing_parcel (id, parcel_id, location_id, created_at, updated_at)"
        " SELECT gen_random_uuid(), parcel.id, location.id, now(), now()"
        " FROM parcel JOIN location ON location.id = parcel.holder_id"
        " WHERE parcel.holder_kind = 'LOCATION' AND parcel.status NOT IN"
        " ('CANCELLED', 'DAMAGED', 'DELIVERED', 'DISPOSED', 'LOST', 'RETURNED')"
        " AND NOT EXISTS (SELECT 1 FROM capacity_hold WHERE capacity_hold.parcel_id = parcel.id"
        " AND capacity_hold.location_id = location.id AND capacity_hold.released_at IS NULL)"
    )


def downgrade() -> None:
    op.drop_table("passing_parcel")
