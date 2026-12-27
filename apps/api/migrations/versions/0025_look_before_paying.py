"""What stays shut until it is paid, and why a recipient did not take a parcel

Revision ID: 0025
Revises: 0024
"""

import sqlalchemy as sa
from alembic import op

revision = "0025"
down_revision = "0024"
branch_labels = None
depends_on = None

ALLOWED = {
    "sealed_goods": ("COSMETICS", "UNDERWEAR", "FOOD_SUPPLEMENTS", "HYGIENE"),
    "refusal_reason": ("NOT_ORDERED", "DAMAGED", "CHANGED_MIND"),
}


def upgrade() -> None:
    for column, values in ALLOWED.items():
        listed = ", ".join(f"'{value}'" for value in values)
        op.add_column("parcel", sa.Column(column, sa.Text(), nullable=True))
        op.create_check_constraint(op.f(f"ck_parcel_{column}"), "parcel", f"{column} IN ({listed})")


def downgrade() -> None:
    for column in reversed(ALLOWED):
        op.drop_constraint(op.f(f"ck_parcel_{column}"), "parcel", type_="check")
        op.drop_column("parcel", column)
