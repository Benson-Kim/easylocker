"""Whether somebody else than its recipient collected a parcel, and a message that says so

Revision ID: 0044
Revises: 0043
"""

import sqlalchemy as sa
from alembic import op

revision = "0044"
down_revision = "0043"
branch_labels = None
depends_on = None

CHAIN = "custody_event"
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
    "'way_in_searched', 'many_phone_checks', 'made_answerable'"
)
BEFORE = "'other_collector'"
KINDS_NOW = KINDS.replace(BEFORE, f"{BEFORE}, 'taken_by_another'")


def _allow(kinds: str) -> None:
    op.drop_constraint(op.f("ck_message_kind"), "message", type_="check")
    op.create_check_constraint(
        op.f("ck_message_kind"), "message", f"kind IN ({kinds})", postgresql_not_valid=True
    )


def upgrade() -> None:
    op.add_column(CHAIN, sa.Column("taken_by", sa.Text(), nullable=True))
    op.create_check_constraint(
        op.f("ck_custody_event_taken_by"),
        CHAIN,
        "taken_by IS NULL OR (kind = 'HANDOVER' AND taken_by IN ('NAMED', 'OTHER'))",
    )
    _allow(KINDS_NOW)
    op.execute("ALTER TABLE message VALIDATE CONSTRAINT ck_message_kind")


def downgrade() -> None:
    """What was sent stays. Only new messages of this kind are refused."""
    _allow(KINDS)
    op.drop_constraint(op.f("ck_custody_event_taken_by"), CHAIN, type_="check")
    op.drop_column(CHAIN, "taken_by")
