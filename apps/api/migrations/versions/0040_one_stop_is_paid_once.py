"""One stop of a rider is paid once, and every record says which one is paid

Revision ID: 0040
Revises: 0039
"""

import sqlalchemy as sa
from alembic import op

revision = "0040"
down_revision = "0039"
branch_labels = None
depends_on = None

VISITS = "door_visit"
FOUND_BY = (("rider_id", "ended_at"), ("rider_id", "visit_id"), ("paid_with",))
PAYS = "'DUE', 'NOT_DUE', 'LOOK', 'WITH_ANOTHER'"


def _allow_pay(pays: str) -> None:
    name = op.f(f"ck_{VISITS}_pay")
    op.drop_constraint(name, VISITS, type_="check")
    op.create_check_constraint(name, VISITS, f"pay IN ({pays})")


def upgrade() -> None:
    """A record that was paid with another did not say with which, so a person looks again."""
    op.add_column(VISITS, sa.Column("paid_with", sa.Uuid(), nullable=True))
    op.create_foreign_key(
        op.f(f"fk_{VISITS}_paid_with_{VISITS}"), VISITS, VISITS, ["paid_with"], ["id"]
    )
    _allow_pay(f"{PAYS}, 'WITH_STOP'")
    op.execute(f"UPDATE {VISITS} SET pay = 'LOOK' WHERE pay = 'WITH_ANOTHER'")
    op.create_check_constraint(
        op.f(f"ck_{VISITS}_paid_with"),
        VISITS,
        "(pay IN ('WITH_ANOTHER', 'WITH_STOP')) = (paid_with IS NOT NULL)",
    )
    for columns in FOUND_BY:
        op.create_index(op.f(f"ix_{VISITS}_{'_'.join(columns)}"), VISITS, list(columns))


def downgrade() -> None:
    for columns in FOUND_BY:
        op.drop_index(op.f(f"ix_{VISITS}_{'_'.join(columns)}"), table_name=VISITS)
    op.drop_constraint(op.f(f"ck_{VISITS}_paid_with"), VISITS, type_="check")
    op.execute(f"UPDATE {VISITS} SET pay = 'WITH_ANOTHER' WHERE pay = 'WITH_STOP'")
    _allow_pay(PAYS)
    op.drop_column(VISITS, "paid_with")
