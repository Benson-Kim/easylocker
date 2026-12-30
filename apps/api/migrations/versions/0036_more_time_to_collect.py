"""A message that names the new last day to collect

Revision ID: 0036
Revises: 0035
"""

from alembic import op

revision = "0036"
down_revision = "0035"
branch_labels = None
depends_on = None

KINDS = (
    "'coming', 'code_at_shop', 'code_for_door', 'code_replaced', 'pay_seller', 'last_day',"
    " 'late', 'going_back', 'fee_returned', 'code_locked', 'payment_waits',"
    " 'payment_wait_ended', 'payment_came', 'payment_not_found', 'payment_waived',"
    " 'money_to_come_back', 'money_said_repaid', 'sealed', 'refused', 'put_back', 'place_out',"
    " 'place_back', 'phone_check', 'code_for_pick_up', 'code_for_return', 'code_for_hand_on',"
    " 'late_to_buyers', 'payment_asked', 'payment_reminder', 'money_to_pay_back', 'place_lost',"
    " 'refused_by_buyer', 'sign_in_code', 'password_changed', 'email_not_accepted',"
    " 'till_changed', 'phone_on_hold', 'terms_will_change', 'emergency_admin', 'many_parcels',"
    " 'new_approver', 'made_answerable'"
)
NEW_KIND = "'more_time'"


AFTER = "'phone_check', "


def upgrade() -> None:
    _allow_kinds(KINDS.replace(AFTER, f"{AFTER}{NEW_KIND}, "))


def downgrade() -> None:
    told = f"SELECT id FROM message WHERE kind = {NEW_KIND}"
    op.execute(f"DELETE FROM message_attempt WHERE message_id IN ({told})")
    op.execute(f"DELETE FROM message WHERE kind = {NEW_KIND}")
    _allow_kinds(KINDS)


def _allow_kinds(kinds: str) -> None:
    op.drop_constraint(op.f("ck_message_kind"), "message", type_="check")
    op.create_check_constraint(op.f("ck_message_kind"), "message", f"kind IN ({kinds})")
