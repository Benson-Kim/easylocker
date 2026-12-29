"""Browsers of people without an account, and the links that lead them to a parcel

Revision ID: 0035
Revises: 0034
"""

import sqlalchemy as sa
from alembic import op

from app.shared.table_access import allow_delete, allow_insert_update

revision = "0035"
down_revision = "0034"
branch_labels = None
depends_on = None

MOMENT = sa.DateTime(timezone=True)
KINDS = (
    "'coming', 'code_at_shop', 'code_for_door', 'code_replaced', 'pay_seller', "
    "'last_day', 'late', 'going_back', 'fee_returned', 'code_locked', "
    "'payment_waits', 'payment_wait_ended', 'payment_came', 'payment_not_found', "
    "'payment_waived', 'money_to_come_back', 'money_said_repaid', 'sealed', "
    "'refused', 'put_back', 'place_out', 'place_back', 'phone_check', "
    "'code_for_pick_up', "
    "'code_for_return', 'code_for_hand_on', 'late_to_buyers', 'payment_asked', "
    "'payment_reminder', 'money_to_pay_back', 'place_lost', 'refused_by_buyer', "
    "'sign_in_code', 'password_changed', 'email_not_accepted', 'till_changed', "
    "'phone_on_hold', 'terms_will_change', 'emergency_admin', "
    "'many_parcels'"
)
NEW_KIND = "'way_in_searched'"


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


def _kinds_of_messages(kinds: str) -> None:
    op.drop_constraint(op.f("ck_message_kind"), "message", type_="check")
    op.create_check_constraint(
        op.f("ck_message_kind"), "message", f"kind IN ({kinds})", postgresql_not_valid=True
    )
    if NEW_KIND in kinds:
        op.execute("ALTER TABLE message VALIDATE CONSTRAINT ck_message_kind")


def upgrade() -> None:
    _opens_a_parcel("buyer_visit", sa.Column("standing", sa.Text(), nullable=False))
    op.create_check_constraint(
        op.f("ck_buyer_visit_standing"), "buyer_visit", "standing IN ('link', 'reader', 'owner')"
    )
    _opens_a_parcel("buyer_link", sa.Column("opened_by", sa.Uuid(), nullable=True))
    op.create_table(
        "buyer_parcel",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("parcel_id", sa.Uuid(), nullable=False),
        sa.Column("accepted_at", MOMENT, nullable=True),
        sa.Column("code_asked_at", MOMENT, nullable=True),
        sa.Column("created_at", MOMENT, nullable=False),
        sa.Column("updated_at", MOMENT, nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_buyer_parcel")),
        sa.ForeignKeyConstraint(
            ["parcel_id"], ["parcel.id"], name=op.f("fk_buyer_parcel_parcel_id_parcel")
        ),
        sa.UniqueConstraint("parcel_id", name=op.f("uq_buyer_parcel_parcel_id")),
    )
    allow_insert_update("buyer_parcel")
    _kinds_of_messages(f"{KINDS}, {NEW_KIND}")


def downgrade() -> None:
    _kinds_of_messages(KINDS)
    op.drop_table("buyer_parcel")
    op.drop_table("buyer_link")
    op.drop_table("buyer_visit")
