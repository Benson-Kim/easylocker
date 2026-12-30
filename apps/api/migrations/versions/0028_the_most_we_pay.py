"""The most we pay for a lost parcel, as its quote named it

Revision ID: 0028
Revises: 0027
"""

import sqlalchemy as sa
from alembic import op

revision = "0028"
down_revision = "0027"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Parcels booked before have none: nobody was told a limit for them."""
    op.add_column("parcel", sa.Column("liability_cap", sa.Numeric(12, 2), nullable=True))
    op.create_check_constraint(op.f("ck_parcel_liability_cap"), "parcel", "liability_cap >= 0")


def downgrade() -> None:
    op.drop_constraint(op.f("ck_parcel_liability_cap"), "parcel", type_="check")
    op.drop_column("parcel", "liability_cap")
