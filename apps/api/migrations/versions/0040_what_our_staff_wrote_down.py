"""Whoever our staff write something down about hears of it, can deny it and is told the outcome

Revision ID: 0040
Revises: 0039
"""

import sqlalchemy as sa
from alembic import op

from app.shared.table_access import allow_insert_update

revision = "0040"
down_revision = "0039"
branch_labels = None
depends_on = None

MOMENT = sa.DateTime(timezone=True)
WORD = "delivery_by_our_word"
ANSWERS = (
    "'record_found', 'seen_there', 'taker_described', 'found_elsewhere', 'our_mistake',"
    " 'not_found', 'your_shop_asked', 'nobody_asked'"
)
TO_RECIPIENTS = (
    "'coming', 'code_at_shop', 'code_for_door', 'code_replaced', 'pay_seller', 'last_day', 'late',"
    " 'going_back', 'fee_returned', 'code_locked', 'payment_waits', 'payment_wait_ended',"
    " 'payment_came', 'payment_not_found', 'payment_waived', 'money_to_come_back',"
    " 'money_said_repaid', 'sealed', 'refused', 'put_back', 'place_out', 'place_back',"
    " 'phone_check', 'more_time', 'not_sent', 'other_collector', 'number_will_change'"
)
TO_OTHERS = (
    "'code_for_pick_up', 'code_for_return', 'code_for_hand_on', 'late_to_buyers', 'payment_asked',"
    " 'payment_reminder', 'money_to_pay_back', 'place_lost', 'refused_by_buyer', 'do_not_send',"
    " 'ask_about_number', 'buyers_number_changes', 'sign_in_code', 'password_changed',"
    " 'email_not_accepted', 'till_changed', 'phone_on_hold', 'terms_will_change',"
    " 'emergency_admin', 'many_parcels', 'new_approver', 'way_in_searched', 'many_phone_checks'"
)
NEW_TO_RECIPIENTS = "'we_wrote_you_have_it', 'what_we_found'"
NEW_TO_OTHERS = "'made_answerable', 'what_we_found_for_you'"
NOTES = "'handed_over', 'put_down'"


def _allow(table: str, rule: str) -> None:
    name = op.f(f"ck_{table}_kind")
    op.drop_constraint(name, table, type_="check")
    op.create_check_constraint(name, table, f"kind IN ({rule})", postgresql_not_valid=True)
    op.execute(f"ALTER TABLE {table} VALIDATE CONSTRAINT {name}")


def upgrade() -> None:
    op.create_table(
        WORD,
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("parcel_id", sa.Uuid(), nullable=False),
        sa.Column("cause_id", sa.Uuid(), nullable=False),
        sa.Column("giver_kind", sa.Text(), nullable=False),
        sa.Column("giver_id", sa.Uuid(), nullable=False),
        sa.Column("people", sa.ARRAY(sa.Uuid()), nullable=False),
        sa.Column("written_at", MOMENT, nullable=False),
        sa.Column("object_until", MOMENT, nullable=False),
        sa.Column("objected_at", MOMENT, nullable=True),
        sa.Column("objected", sa.Text(), nullable=True),
        sa.Column("undone_at", MOMENT, nullable=True),
        sa.Column("created_at", MOMENT, nullable=False),
        sa.Column("updated_at", MOMENT, nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f(f"pk_{WORD}")),
        sa.ForeignKeyConstraint(
            ["parcel_id"], ["parcel.id"], name=op.f(f"fk_{WORD}_parcel_id_parcel")
        ),
        sa.CheckConstraint(
            "giver_kind IN ('SELLER', 'RIDER', 'LOCATION', 'COMPARTMENT', 'RECIPIENT',"
            " 'OPERATOR')",
            name=op.f(f"ck_{WORD}_giver_kind"),
        ),
        sa.CheckConstraint(
            "objected IN ('on_the_page', 'by_calling', 'by_ussd')",
            name=op.f(f"ck_{WORD}_objected"),
        ),
        sa.CheckConstraint(
            "(objected_at IS NULL) = (objected IS NULL)"
            " AND (undone_at IS NULL OR objected_at IS NOT NULL)"
            " AND object_until >= written_at",
            name=op.f(f"ck_{WORD}_in_order"),
        ),
    )
    op.create_index(op.f(f"ix_{WORD}_parcel_id_written_at"), WORD, ["parcel_id", "written_at"])
    op.create_index(op.f(f"uq_{WORD}_cause_id"), WORD, ["cause_id"], unique=True)
    allow_insert_update(WORD)
    op.add_column("custody_exception", sa.Column("answer", sa.Text(), nullable=True))
    op.create_check_constraint(
        op.f("ck_custody_exception_answer"), "custody_exception", f"answer IN ({ANSWERS})"
    )
    op.create_check_constraint(
        op.f("ck_custody_exception_answered"),
        "custody_exception",
        "answer IS NULL OR (status = 'resolved' AND kind = 'unconfirmed')",
    )
    _allow("custody_exception_note", f"{NOTES}, 'said'")
    _allow("message", f"{TO_RECIPIENTS}, {NEW_TO_RECIPIENTS}, {TO_OTHERS}, {NEW_TO_OTHERS}")


def downgrade() -> None:
    new = f"{NEW_TO_RECIPIENTS}, {NEW_TO_OTHERS}"
    told = f"SELECT id FROM message WHERE kind IN ({new})"
    op.execute(f"DELETE FROM message_attempt WHERE message_id IN ({told})")
    op.execute(f"DELETE FROM message WHERE kind IN ({new})")
    _allow("message", f"{TO_RECIPIENTS}, {TO_OTHERS}")
    guard = "custody_exception_note_refuse_mutation"
    op.execute(f"ALTER TABLE custody_exception_note DISABLE TRIGGER {guard}")
    op.execute("DELETE FROM custody_exception_note WHERE kind = 'said'")
    op.execute(f"ALTER TABLE custody_exception_note ENABLE ALWAYS TRIGGER {guard}")
    _allow("custody_exception_note", NOTES)
    op.drop_constraint(op.f("ck_custody_exception_answered"), "custody_exception", type_="check")
    op.drop_constraint(op.f("ck_custody_exception_answer"), "custody_exception", type_="check")
    op.drop_column("custody_exception", "answer")
    op.drop_table(WORD)
