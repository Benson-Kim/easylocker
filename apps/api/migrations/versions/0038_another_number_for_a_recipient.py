"""Another number for a recipient once the parcel has left its seller

Revision ID: 0038
Revises: 0037
"""

import sqlalchemy as sa
from alembic import op

from app.shared.table_access import allow_insert_update

revision = "0038"
down_revision = "0037"
branch_labels = None
depends_on = None

MOMENT = sa.DateTime(timezone=True)
TABLE = "recipient_phone_change"
STILL_OPEN = "status IN ('written', 'waiting', 'objected')"
TASKS = (
    "'not_holder', 'grant_reused', 'bad_grant', 'revoked_device', 'device_not_active',"
    " 'wrong_device', 'after_terminal', 'wrong_state', 'bad_time', 'quarantined',"
    " 'unconfirmed', 'contents_unknown', 'sequence_gap', 'missing_events', 'put_back',"
    " 'collected_after_cancel', 'code_locked', 'standing_still', 'phone_on_hold',"
    " 'left_with_parcels', 'rider_silent', 'released_in_fault'"
)
MESSAGE_TASK = "'message_not_delivered'"
NEW_TASKS = "'number_change_asked', 'number_change_objected'"
TASK_AFTERWARDS = "'given_to_earlier_number'"
ONE_AT_A_TIME = "'code_locked', 'standing_still', 'message_not_delivered'"
APPROVALS = "'extra_code', 'take_custody', 'accept_hand_over', 'correct_holder'"
NEW_APPROVAL = "'change_recipient_phone'"
MESSAGES = (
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
NEW_MESSAGES = "'number_will_change', 'ask_about_number', 'buyers_number_changes'"

PEOPLE = ("seller_agreed_by", "first_person", "second_person", "decided_by")


def _person(name: str, *, nullable: bool = True) -> tuple[sa.Column, sa.ForeignKeyConstraint]:
    return (
        sa.Column(name, sa.Uuid(), nullable=nullable),
        sa.ForeignKeyConstraint([name], ["user.id"], name=op.f(f"fk_{TABLE}_{name}_user")),
    )


def _allow(table: str, rule: str) -> None:
    name = op.f(f"ck_{table}_kind")
    op.drop_constraint(name, table, type_="check")
    op.create_check_constraint(name, table, f"kind IN ({rule})", postgresql_not_valid=True)
    op.execute(f"ALTER TABLE {table} VALIDATE CONSTRAINT {name}")


def _tasks(kinds: str, one_at_a_time: str) -> None:
    _allow("custody_exception", kinds)
    op.drop_index("uq_custody_exception_one_task", table_name="custody_exception")
    op.create_index(
        "uq_custody_exception_one_task",
        "custody_exception",
        ["parcel_id", "kind"],
        unique=True,
        postgresql_where=sa.text(f"status <> 'resolved' AND kind IN ({one_at_a_time})"),
    )


def upgrade() -> None:
    written_by, writes = _person("written_by", nullable=False)
    people = [_person(name) for name in PEOPLE]
    column = {name: one for name, (one, _) in zip(PEOPLE, people, strict=True)}
    op.create_table(
        TABLE,
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("parcel_id", sa.Uuid(), nullable=False),
        sa.Column("seller_organisation_id", sa.Uuid(), nullable=False),
        sa.Column("from_phone", sa.Text(), nullable=False),
        sa.Column("to_phone", sa.Text(), nullable=False),
        sa.Column("because", sa.Text(), nullable=False),
        sa.Column("evidence", sa.Text(), nullable=False),
        written_by,
        sa.Column("by_seller", sa.Boolean(), nullable=False),
        sa.Column("status", sa.Text(), nullable=False),
        column["seller_agreed_by"],
        sa.Column("seller_agreed_at", MOMENT, nullable=True),
        column["first_person"],
        column["second_person"],
        sa.Column("started_at", MOMENT, nullable=True),
        sa.Column("takes_effect_at", MOMENT, nullable=True),
        sa.Column("objected_by", sa.Text(), nullable=True),
        sa.Column("objected_at", MOMENT, nullable=True),
        column["decided_by"],
        sa.Column("decided_at", MOMENT, nullable=True),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column("ended_at", MOMENT, nullable=True),
        sa.Column("created_at", MOMENT, nullable=False),
        sa.Column("updated_at", MOMENT, nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f(f"pk_{TABLE}")),
        sa.ForeignKeyConstraint(
            ["parcel_id"], ["parcel.id"], name=op.f(f"fk_{TABLE}_parcel_id_parcel")
        ),
        sa.ForeignKeyConstraint(
            ["seller_organisation_id"],
            ["organisation.id"],
            name=op.f(f"fk_{TABLE}_seller_organisation_id_organisation"),
        ),
        writes,
        *(key for _, key in people),
        sa.CheckConstraint(
            "because IN ('mistyped', 'phone_lost', 'new_number')", name=op.f(f"ck_{TABLE}_because")
        ),
        sa.CheckConstraint(
            "status IN ('written', 'waiting', 'objected', 'done', 'withdrawn', 'overtaken')",
            name=op.f(f"ck_{TABLE}_status"),
        ),
        sa.CheckConstraint(
            "objected_by IN ('recipient', 'seller', 'staff')", name=op.f(f"ck_{TABLE}_objected_by")
        ),
        sa.CheckConstraint(
            "from_phone <> to_phone AND evidence <> ''", name=op.f(f"ck_{TABLE}_filled")
        ),
        sa.CheckConstraint(
            "num_nulls(first_person, second_person, started_at, takes_effect_at) IN (0, 4)"
            " AND (started_at IS NOT NULL OR status IN ('written', 'withdrawn', 'overtaken'))",
            name=op.f(f"ck_{TABLE}_started"),
        ),
        sa.CheckConstraint(
            "started_at IS NULL OR (first_person <> second_person"
            " AND seller_agreed_at IS NOT NULL)",
            name=op.f(f"ck_{TABLE}_agreed"),
        ),
        sa.CheckConstraint(
            "(decided_by IS NULL) = (decided_at IS NULL)"
            " AND (decided_by IS NULL OR (objected_at IS NOT NULL"
            " AND decided_by NOT IN (first_person, second_person)))",
            name=op.f(f"ck_{TABLE}_third_person"),
        ),
        sa.CheckConstraint(
            f"(ended_at IS NULL) = ({STILL_OPEN})"
            " AND (status <> 'objected' OR objected_at IS NOT NULL)",
            name=op.f(f"ck_{TABLE}_ended"),
        ),
    )
    op.create_index(
        f"uq_{TABLE}_open",
        TABLE,
        ["parcel_id"],
        unique=True,
        postgresql_where=sa.text(STILL_OPEN),
    )
    for columns in (
        ["parcel_id", "created_at", "id"],
        ["written_by", "created_at"],
        ["to_phone", "created_at"],
    ):
        op.create_index(op.f(f"ix_{TABLE}_{'_'.join(columns)}"), TABLE, columns)
    allow_insert_update(TABLE)
    _allow("approval", f"{APPROVALS}, {NEW_APPROVAL}")
    _tasks(
        f"{TASKS}, {MESSAGE_TASK}, {NEW_TASKS}, {TASK_AFTERWARDS}", f"{ONE_AT_A_TIME}, {NEW_TASKS}"
    )
    to_recipient = MESSAGES.replace("'other_collector'", "'other_collector', 'number_will_change'")
    to_seller = "'do_not_send', 'ask_about_number', 'buyers_number_changes'"
    _allow("message", to_recipient.replace("'do_not_send'", to_seller))


def downgrade() -> None:
    told = f"SELECT id FROM message WHERE kind IN ({NEW_MESSAGES})"
    op.execute(f"DELETE FROM message_attempt WHERE message_id IN ({told})")
    op.execute(f"DELETE FROM message WHERE kind IN ({NEW_MESSAGES})")
    op.execute(f"DELETE FROM custody_exception WHERE kind IN ({NEW_TASKS}, {TASK_AFTERWARDS})")
    op.execute(f"DELETE FROM approval WHERE kind = {NEW_APPROVAL}")
    _allow("message", MESSAGES)
    _tasks(f"{TASKS}, {MESSAGE_TASK}", ONE_AT_A_TIME)
    _allow("approval", APPROVALS)
    op.drop_table(TABLE)
