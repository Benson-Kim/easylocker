"""Failed visits to a door count, and those that were not the recipient's doing are kept apart

Revision ID: 0020
Revises: 0019
"""

import sqlalchemy as sa
from alembic import op

revision = "0020"
down_revision = "0019"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "parcel",
        sa.Column("uncounted_visits", sa.Integer(), server_default=sa.text("0"), nullable=False),
    )
    op.add_column("parcel", sa.Column("last_visit_at", sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    op.drop_column("parcel", "last_visit_at")
    op.drop_column("parcel", "uncounted_visits")
