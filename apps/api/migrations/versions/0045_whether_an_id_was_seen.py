"""Whether whoever collected a parcel showed an ID, and that its recipient came themselves

Revision ID: 0045
Revises: 0044
"""

import sqlalchemy as sa
from alembic import op

revision = "0045"
down_revision = "0044"
branch_labels = None
depends_on = None

CHAIN = "custody_event"


def _allow(who: str) -> None:
    op.drop_constraint(op.f("ck_custody_event_taken_by"), CHAIN, type_="check")
    op.create_check_constraint(
        op.f("ck_custody_event_taken_by"),
        CHAIN,
        f"taken_by IS NULL OR (kind = 'HANDOVER' AND taken_by IN ({who}))",
        postgresql_not_valid=True,
    )


def upgrade() -> None:
    op.add_column(CHAIN, sa.Column("id_seen", sa.Boolean(), nullable=True))
    op.create_check_constraint(
        op.f("ck_custody_event_id_seen"), CHAIN, "id_seen IS NULL OR taken_by IS NOT NULL"
    )
    _allow("'RECIPIENT', 'NAMED', 'OTHER'")
    op.execute(f"ALTER TABLE {CHAIN} VALIDATE CONSTRAINT ck_custody_event_taken_by")


def downgrade() -> None:
    """What was written stays. Only new hand-overs that say more are refused."""
    _allow("'NAMED', 'OTHER'")
    op.drop_constraint(op.f("ck_custody_event_id_seen"), CHAIN, type_="check")
    op.drop_column(CHAIN, "id_seen")
