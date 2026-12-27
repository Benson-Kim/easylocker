"""Browsers of people without an account, and the links that lead them to a parcel

Revision ID: 0031
Revises: 0030
"""

import sqlalchemy as sa
from alembic import op

from app.shared.table_access import allow_delete, allow_insert_update

revision = "0031"
down_revision = "0030"
branch_labels = None
depends_on = None

MOMENT = sa.DateTime(timezone=True)


def _opens_a_parcel(table: str, *more: sa.Column) -> None:
    op.create_table(
        table,
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("parcel_id", sa.Uuid(), nullable=False),
        sa.Column("token_hash", sa.LargeBinary(), nullable=False),
        sa.Column("phone_mark", sa.LargeBinary(), nullable=False),
        *more,
        sa.Column("expires_at", MOMENT, nullable=False),
        sa.Column("created_at", MOMENT, nullable=False),
        sa.Column("updated_at", MOMENT, nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f(f"pk_{table}")),
        sa.ForeignKeyConstraint(
            ["parcel_id"], ["parcel.id"], name=op.f(f"fk_{table}_parcel_id_parcel")
        ),
        sa.UniqueConstraint("token_hash", name=op.f(f"uq_{table}_token_hash")),
    )
    op.create_index(op.f(f"ix_{table}_parcel_id"), table, ["parcel_id"])
    op.create_index(op.f(f"ix_{table}_expires_at"), table, ["expires_at"])
    allow_insert_update(table)
    allow_delete(table)


def upgrade() -> None:
    _opens_a_parcel("buyer_visit", sa.Column("standing", sa.Text(), nullable=False))
    op.create_check_constraint(
        op.f("ck_buyer_visit_standing"), "buyer_visit", "standing IN ('link', 'reader', 'owner')"
    )
    _opens_a_parcel("buyer_link", sa.Column("opened_by", sa.Uuid(), nullable=True))


def downgrade() -> None:
    op.drop_table("buyer_link")
    op.drop_table("buyer_visit")
