"""When a location could not be relied on, so that nobody loses that time

Revision ID: 0024
Revises: 0023
"""

import sqlalchemy as sa
from alembic import op

from app.shared.table_access import allow_insert_update

revision = "0024"
down_revision = "0023"
branch_labels = None
depends_on = None

TABLE = "location_outage"
MOMENT = sa.DateTime(timezone=True)


def upgrade() -> None:
    op.create_table(
        TABLE,
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("location_id", sa.Uuid(), nullable=False),
        sa.Column("started_at", MOMENT, nullable=False),
        sa.Column("ended_at", MOMENT, nullable=True),
        sa.Column("people_told", sa.Boolean(), nullable=False),
        sa.Column("time_returned_at", MOMENT, nullable=True),
        sa.CheckConstraint("ended_at >= started_at", name=op.f("ck_location_outage_ended")),
        sa.CheckConstraint(
            "time_returned_at IS NULL OR ended_at IS NOT NULL",
            name=op.f("ck_location_outage_returned"),
        ),
        sa.ForeignKeyConstraint(
            ["location_id"], ["location.id"], name=op.f("fk_location_outage_location_id_location")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_location_outage")),
    )
    op.create_index(
        "uq_location_outage_open",
        TABLE,
        ["location_id"],
        unique=True,
        postgresql_where=sa.text("ended_at IS NULL"),
    )
    op.create_index(
        "ix_location_outage_owed",
        TABLE,
        ["location_id"],
        postgresql_where=sa.text("time_returned_at IS NULL"),
    )
    allow_insert_update(TABLE)
    op.execute(
        sa.text(
            "INSERT INTO location_outage (id, location_id, started_at, people_told)"
            " SELECT gen_random_uuid(), id, updated_at, true FROM location"
            " WHERE status IN ('offline', 'fault', 'suspended')"
        )
    )


def downgrade() -> None:
    op.drop_table(TABLE)
