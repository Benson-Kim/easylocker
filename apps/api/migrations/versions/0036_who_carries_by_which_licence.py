"""Who carries each part of the way, and by which licence

Revision ID: 0036
Revises: 0035
"""

import sqlalchemy as sa
from alembic import op

revision = "0036"
down_revision = "0035"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("parcel_leg", sa.Column("carrier_name", sa.Text(), nullable=True))
    op.add_column("parcel_leg", sa.Column("carrier_licence", sa.Text(), nullable=True))
    op.create_check_constraint(
        op.f("ck_parcel_leg_licence"),
        "parcel_leg",
        "(carrier_name IS NULL) = (carrier_licence IS NULL)",
    )


def downgrade() -> None:
    op.drop_constraint(op.f("ck_parcel_leg_licence"), "parcel_leg", type_="check")
    op.drop_column("parcel_leg", "carrier_licence")
    op.drop_column("parcel_leg", "carrier_name")
