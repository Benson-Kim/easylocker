"""A number that a seller corrected alone is kept, because the parcel may have left before that

Revision ID: 0041
Revises: 0040
"""

import sqlalchemy as sa
from alembic import op

revision = "0041"
down_revision = "0040"
branch_labels = None
depends_on = None

TABLE = "recipient_phone_change"
STARTED = (
    "num_nulls(first_person, second_person, started_at, takes_effect_at) IN (0, 4)"
    " AND (started_at IS NOT NULL OR status IN ('written', 'withdrawn', 'overtaken'){})"
)


def _replace(name: str, rule: str) -> None:
    full = op.f(f"ck_{TABLE}_{name}")
    op.drop_constraint(full, TABLE, type_="check")
    op.create_check_constraint(full, TABLE, rule)


def upgrade() -> None:
    op.add_column(
        TABLE, sa.Column("alone", sa.Boolean(), nullable=False, server_default=sa.false())
    )
    op.alter_column(TABLE, "alone", server_default=None)
    op.add_column(TABLE, sa.Column("late_at", sa.DateTime(timezone=True), nullable=True))
    _replace("filled", "from_phone <> to_phone AND (alone OR evidence <> '')")
    _replace("started", STARTED.format(" OR (alone AND status = 'done')"))
    op.create_check_constraint(op.f(f"ck_{TABLE}_late"), TABLE, "late_at IS NULL OR alone")
    op.create_check_constraint(op.f(f"ck_{TABLE}_alone"), TABLE, "NOT alone OR by_seller")


def downgrade() -> None:
    """What waits for our staff keeps the number that the parcel had when it left."""
    op.execute(f"DELETE FROM {TABLE} WHERE alone")
    op.drop_constraint(op.f(f"ck_{TABLE}_alone"), TABLE, type_="check")
    op.drop_constraint(op.f(f"ck_{TABLE}_late"), TABLE, type_="check")
    _replace("started", STARTED.format(""))
    _replace("filled", "from_phone <> to_phone AND evidence <> ''")
    op.drop_column(TABLE, "late_at")
    op.drop_column(TABLE, "alone")
