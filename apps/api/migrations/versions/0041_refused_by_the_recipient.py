"""Whether a recipient refused a parcel themselves, or somebody else wrote it down

Revision ID: 0041
Revises: 0040
"""

import sqlalchemy as sa
from alembic import op

revision = "0041"
down_revision = "0040"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "parcel",
        sa.Column("refused_by_recipient", sa.Boolean(), server_default=sa.false(), nullable=False),
    )


def downgrade() -> None:
    op.drop_column("parcel", "refused_by_recipient")
