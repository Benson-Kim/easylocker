"""When a seller was really told that a recipient says they paid

Revision ID: 0022
Revises: 0021
"""

import sqlalchemy as sa
from alembic import op

revision = "0022"
down_revision = "0021"
branch_labels = None
depends_on = None

TABLE = "cod_record"
MOMENT = sa.DateTime(timezone=True)
COLUMNS = ("claim_made_at", "seller_asked_at", "seller_ask_failed_at")


def upgrade() -> None:
    for name in COLUMNS:
        op.add_column(TABLE, sa.Column(name, MOMENT, nullable=True))
    op.add_column(TABLE, sa.Column("seller_asked_by", sa.Text(), nullable=True))
    op.create_check_constraint(
        op.f("ck_cod_record_seller_asked_by"),
        TABLE,
        "seller_asked_by IN ('sms', 'whatsapp', 'push')",
    )
    op.create_check_constraint(
        op.f("ck_cod_record_seller_asked"),
        TABLE,
        "(seller_asked_at IS NULL) = (seller_asked_by IS NULL)"
        " AND num_nonnulls(seller_asked_at, seller_ask_failed_at) < 2",
    )


def downgrade() -> None:
    for name in ("seller_asked", "seller_asked_by"):
        op.drop_constraint(op.f(f"ck_cod_record_{name}"), TABLE, type_="check")
    for name in ("seller_asked_by", *COLUMNS):
        op.drop_column(TABLE, name)
