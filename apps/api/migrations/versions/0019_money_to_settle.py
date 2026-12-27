"""Money of a parcel that ended without a delivery stays in a list until it is settled

Revision ID: 0019
Revises: 0018
"""

import sqlalchemy as sa
from alembic import op

revision = "0019"
down_revision = "0018"
branch_labels = None
depends_on = None

TABLE = "cod_record"
MOMENT = sa.DateTime(timezone=True)


def upgrade() -> None:
    op.add_column(
        TABLE, sa.Column("claims", sa.Integer(), server_default=sa.text("0"), nullable=False)
    )
    for name in (
        "wait_ended_at",
        "to_settle_since",
        "settlement_with_support_since",
        "repaid_at",
        "settled_at",
    ):
        op.add_column(TABLE, sa.Column(name, MOMENT, nullable=True))
    for name in ("repaid_by_id", "settled_by_id"):
        op.add_column(TABLE, sa.Column(name, sa.Uuid(), nullable=True))
        op.create_foreign_key(op.f(f"fk_cod_record_{name}_user"), TABLE, "user", [name], ["id"])
    for name in ("settlement", "settlement_note"):
        op.add_column(TABLE, sa.Column(name, sa.Text(), nullable=True))
    op.execute(f"UPDATE {TABLE} SET claims = 1 WHERE claimed_at IS NOT NULL")
    op.create_check_constraint(
        op.f("ck_cod_record_settlement"),
        TABLE,
        "settlement IN ('PAID_BACK', 'NOTHING_WAS_PAID', 'AGREED_BETWEEN_THEM', 'NOT_RECOVERED')",
    )
    op.create_check_constraint(
        op.f("ck_cod_record_settled"),
        TABLE,
        "(to_settle_since IS NOT NULL OR num_nonnulls(settlement_with_support_since,"
        " repaid_at, settled_at) = 0)"
        " AND (repaid_at IS NULL) = (repaid_by_id IS NULL)"
        " AND num_nulls(settled_at, settled_by_id, settlement, settlement_note) IN (0, 4)",
    )
    op.create_index(
        "ix_cod_record_to_settle",
        TABLE,
        ["created_at", "id"],
        postgresql_where=sa.text("to_settle_since IS NOT NULL AND settled_at IS NULL"),
    )


def downgrade() -> None:
    op.drop_index("ix_cod_record_to_settle", table_name=TABLE)
    for name in ("settled", "settlement"):
        op.drop_constraint(op.f(f"ck_cod_record_{name}"), TABLE, type_="check")
    for name in (
        "settlement_note",
        "settlement",
        "settled_by_id",
        "settled_at",
        "repaid_by_id",
        "repaid_at",
        "settlement_with_support_since",
        "to_settle_since",
        "wait_ended_at",
        "claims",
    ):
        op.drop_column(TABLE, name)
