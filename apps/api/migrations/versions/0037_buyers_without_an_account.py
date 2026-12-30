"""Browsers of people without an account, and the links that lead them to a parcel

Revision ID: 0037
Revises: 0036
"""

import sqlalchemy as sa
from alembic import op

from app.shared.table_access import allow_delete, allow_insert_update

revision = "0037"
down_revision = "0036"
branch_labels = None
depends_on = None

MOMENT = sa.DateTime(timezone=True)
KINDS = (
    "'coming', 'code_at_shop', 'code_for_door', 'code_replaced', 'pay_seller', "
    "'last_day', 'late', 'going_back', 'fee_returned', 'code_locked', "
    "'payment_waits', 'payment_wait_ended', 'payment_came', 'payment_not_found', "
    "'payment_waived', 'money_to_come_back', 'money_said_repaid', 'sealed', "
    "'refused', 'put_back', 'place_out', 'place_back', 'phone_check', 'more_time', "
    "'code_for_pick_up', "
    "'code_for_return', 'code_for_hand_on', 'late_to_buyers', 'payment_asked', "
    "'payment_reminder', 'money_to_pay_back', 'place_lost', 'refused_by_buyer', "
    "'sign_in_code', 'password_changed', 'email_not_accepted', 'till_changed', "
    "'phone_on_hold', 'terms_will_change', 'emergency_admin', "
    "'many_parcels', 'new_approver'"
)
KINDS_NOW = (
    "'coming', 'code_at_shop', 'code_for_door', 'code_replaced', 'pay_seller', "
    "'last_day', 'late', 'going_back', 'fee_returned', 'code_locked', 'payment_waits', "
    "'payment_wait_ended', 'payment_came', 'payment_not_found', 'payment_waived', "
    "'money_to_come_back', 'money_said_repaid', 'sealed', 'refused', 'put_back', "
    "'place_out', 'place_back', 'phone_check', 'more_time', 'not_sent', "
    "'other_collector', "
    "'code_for_pick_up', 'code_for_return', 'code_for_hand_on', 'late_to_buyers', "
    "'payment_asked', 'payment_reminder', 'money_to_pay_back', 'place_lost', "
    "'refused_by_buyer', 'do_not_send', 'sign_in_code', 'password_changed', "
    "'email_not_accepted', 'till_changed', 'phone_on_hold', 'terms_will_change', "
    "'emergency_admin', 'many_parcels', 'new_approver', "
    "'way_in_searched', 'many_phone_checks'"
)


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
    if kinds is KINDS_NOW:
        op.execute("ALTER TABLE message VALIDATE CONSTRAINT ck_message_kind")


def upgrade() -> None:
    _opens_a_parcel(
        "buyer_visit",
        sa.Column("standing", sa.Text(), nullable=False),
        sa.Column("phone_checked_until", MOMENT, nullable=True),
    )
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
        sa.Column("refused_at", MOMENT, nullable=True),
        sa.Column("collector_name", sa.Text(), nullable=True),
        sa.Column("collector_at", MOMENT, nullable=True),
        sa.Column("collector_gone_at", MOMENT, nullable=True),
        sa.Column("code_was_replaced", sa.Boolean(), nullable=False),
        sa.Column("created_at", MOMENT, nullable=False),
        sa.Column("updated_at", MOMENT, nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_buyer_parcel")),
        sa.ForeignKeyConstraint(
            ["parcel_id"], ["parcel.id"], name=op.f("fk_buyer_parcel_parcel_id_parcel")
        ),
        sa.UniqueConstraint("parcel_id", name=op.f("uq_buyer_parcel_parcel_id")),
    )
    allow_insert_update("buyer_parcel")
    op.create_table(
        "buyer_phone_check",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("parcel_id", sa.Uuid(), nullable=True),
        sa.Column("visit_id", sa.Uuid(), nullable=True),
        sa.Column("token_hash", sa.LargeBinary(), nullable=True),
        sa.Column("wish", sa.Text(), nullable=False),
        sa.Column("wrong_tries", sa.Integer(), nullable=False),
        sa.Column("expires_at", MOMENT, nullable=False),
        sa.Column("used_at", MOMENT, nullable=True),
        sa.Column("sent_at", MOMENT, nullable=True),
        sa.Column("was_held", sa.Boolean(), nullable=False),
        sa.Column("language", sa.Text(), nullable=True),
        sa.Column("created_at", MOMENT, nullable=False),
        sa.Column("updated_at", MOMENT, nullable=False),
        sa.CheckConstraint(
            "num_nonnulls(visit_id, token_hash) = 1", name=op.f("ck_buyer_phone_check_asked_by")
        ),
        sa.CheckConstraint(
            "wish IN ('other_collector', 'other_place', 'refuse', 'see')",
            name=op.f("ck_buyer_phone_check_wish"),
        ),
        sa.CheckConstraint(
            "language IN ('en', 'sw')", name=op.f("ck_buyer_phone_check_language")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_buyer_phone_check")),
        sa.ForeignKeyConstraint(
            ["parcel_id"], ["parcel.id"], name=op.f("fk_buyer_phone_check_parcel_id_parcel")
        ),
        sa.UniqueConstraint("token_hash", name=op.f("uq_buyer_phone_check_token_hash")),
    )
    op.create_index(
        op.f("ix_buyer_phone_check_parcel_id_created_at"),
        "buyer_phone_check",
        ["parcel_id", "created_at"],
    )
    op.create_index(op.f("ix_buyer_phone_check_expires_at"), "buyer_phone_check", ["expires_at"])
    op.create_index(op.f("ix_buyer_phone_check_created_at"), "buyer_phone_check", ["created_at"])
    allow_insert_update("buyer_phone_check")
    allow_delete("buyer_phone_check")
    _kinds_of_messages(KINDS_NOW)
    op.add_column(
        "parcel",
        sa.Column("is_discreet", sa.Boolean(), server_default=sa.text("false"), nullable=False),
    )


def downgrade() -> None:
    op.drop_column("parcel", "is_discreet")
    _kinds_of_messages(KINDS)
    op.drop_table("buyer_phone_check")
    op.drop_table("buyer_parcel")
    op.drop_table("buyer_link")
    op.drop_table("buyer_visit")
