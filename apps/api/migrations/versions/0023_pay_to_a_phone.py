"""A seller's buyers may pay to Pochi la Biashara, and compare the name of the payee

Revision ID: 0023
Revises: 0022
"""

import sqlalchemy as sa
from alembic import op

revision = "0023"
down_revision = "0022"
branch_labels = None
depends_on = None

POCHI = r"~ '^\+254[17][0-9]{8}$'"
SELLER, RECORD = "seller_profile", "cod_record"
ADDED = (
    (SELLER, "pochi_number"),
    (SELLER, "payee_name"),
    (RECORD, "payee_pochi"),
    (RECORD, "payee_name"),
)


def _check(table: str, name: str, rule: str) -> None:
    op.create_check_constraint(op.f(f"ck_{table}_{name}"), table, rule)


def upgrade() -> None:
    for table, column in ADDED:
        op.add_column(table, sa.Column(column, sa.Text(), nullable=True))
    op.alter_column(SELLER, "default_till", nullable=True)
    _check(SELLER, "pochi_number", f"pochi_number {POCHI}")
    _check(SELLER, "one_payee", "num_nonnulls(default_till, pochi_number) = 1")
    _check(RECORD, "payee_pochi", f"payee_pochi {POCHI}")
    _check(RECORD, "one_payee", "num_nonnulls(payee_till, payee_pochi) < 2")


def downgrade() -> None:
    """The previous release knows tills only. A seller with Pochi has to set a till again, and a
    parcel booked with Pochi has no payee any more, so tell those sellers first."""
    op.execute(sa.text("DELETE FROM seller_profile WHERE default_till IS NULL"))
    for name in ("one_payee", "payee_pochi"):
        op.drop_constraint(op.f(f"ck_{RECORD}_{name}"), RECORD, type_="check")
    for name in ("one_payee", "pochi_number"):
        op.drop_constraint(op.f(f"ck_{SELLER}_{name}"), SELLER, type_="check")
    op.alter_column(SELLER, "default_till", nullable=False)
    for table, column in ADDED:
        op.drop_column(table, column)
