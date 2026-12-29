"""What was shown and done in one call to the menu of a basic phone

Revision ID: 0038
Revises: 0037
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

from app.shared.table_access import allow_delete, allow_insert_update

revision = "0038"
down_revision = "0037"
branch_labels = None
depends_on = None

MOMENT = sa.DateTime(timezone=True)
KINDS = (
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
NEW_KINDS = "'phone_menu_unusual', 'answered_by_menu'"


def upgrade() -> None:
    op.create_table(
        "ussd_session",
        sa.Column("provider", sa.Text(), nullable=False),
        sa.Column("reference", sa.Text(), nullable=False),
        sa.Column("phone", sa.Text(), nullable=False),
        sa.Column("language", sa.Text(), nullable=False),
        sa.Column("place", sa.Text(), nullable=True),
        sa.Column("facts", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("heard", sa.Text(), nullable=False),
        sa.Column("answer", sa.Text(), nullable=True),
        sa.Column("committed", sa.Boolean(), nullable=False),
        sa.Column("steps", sa.Integer(), nullable=False),
        sa.Column("expires_at", MOMENT, nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("updated_at", MOMENT, nullable=False),
        sa.Column("created_at", MOMENT, nullable=False),
        sa.CheckConstraint("language IN ('en', 'sw')", name=op.f("ck_ussd_session_language")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_ussd_session")),
        sa.UniqueConstraint(
            "provider", "reference", name=op.f("uq_ussd_session_provider_reference")
        ),
    )
    op.create_index(op.f("ix_ussd_session_created_at"), "ussd_session", ["created_at"])
    allow_insert_update("ussd_session")
    allow_delete("ussd_session")
    _allow_kinds(f"{KINDS}, {NEW_KINDS}")


def downgrade() -> None:
    told = f"SELECT id FROM message WHERE kind IN ({NEW_KINDS})"
    op.execute(f"DELETE FROM message_attempt WHERE message_id IN ({told})")
    op.execute(f"DELETE FROM message WHERE kind IN ({NEW_KINDS})")
    _allow_kinds(KINDS)
    op.drop_table("ussd_session")


def _allow_kinds(kinds: str) -> None:
    op.drop_constraint(op.f("ck_message_kind"), "message", type_="check")
    op.create_check_constraint(op.f("ck_message_kind"), "message", f"kind IN ({kinds})")
