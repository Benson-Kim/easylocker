"""Messages about a hold, our terms, a parcel put down to somebody, and claims

Revision ID: 0065
Revises: 0064
"""

from alembic import op

revision = "0065"
down_revision = "0064"
branch_labels = None
depends_on = None

KINDS = (
    "'coming', 'code_at_shop', 'code_for_door', 'code_replaced', 'pay_seller', "
    "'last_day', 'late', 'going_back', 'fee_returned', 'code_locked', "
    "'payment_waits', 'payment_wait_ended', 'payment_came', 'payment_not_found', "
    "'payment_waived', 'money_to_come_back', 'money_said_repaid', 'sealed', "
    "'refused', 'put_back', 'place_out', 'place_back', 'phone_check', "
    "'more_time', 'not_sent', 'other_collector', 'taken_by_another', "
    "'code_for_pick_up', 'code_for_return', 'code_for_hand_on', 'late_to_buyers', "
    "'payment_asked', 'payment_reminder', 'money_to_pay_back', 'place_lost', "
    "'refused_by_buyer', 'do_not_send', 'sign_in_code', 'password_changed', "
    "'email_not_accepted', 'till_changed', 'phone_on_hold', 'terms_will_change', "
    "'emergency_admin', 'many_parcels', 'new_approver', 'way_in_searched', "
    "'many_phone_checks'"
)
NEW_KINDS = (
    "'hold_overdue', 'made_answerable', 'seller_terms', 'grave_claim', 'claims_wait', "
    "'claim_answered'"
)


def _allow(kinds: str) -> None:
    op.drop_constraint(op.f("ck_message_kind"), "message", type_="check")
    op.create_check_constraint(
        op.f("ck_message_kind"), "message", f"kind IN ({kinds})", postgresql_not_valid=True
    )


def upgrade() -> None:
    _allow(f"{KINDS}, {NEW_KINDS}")
    op.execute("ALTER TABLE message VALIDATE CONSTRAINT ck_message_kind")


def downgrade() -> None:
    """What was sent stays. Only new messages of these kinds are refused."""
    _allow(KINDS)
