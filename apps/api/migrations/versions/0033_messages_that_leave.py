"""Every message is a row before it is sent, with each try and what became of it

Revision ID: 0033
Revises: 0032
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

from app.shared.table_access import allow_delete, allow_insert_update

revision = "0033"
down_revision = "0032"
branch_labels = None
depends_on = None

MOMENT = sa.DateTime(timezone=True)
KINDS = (
    "kind IN ("
    "'coming', 'code_at_shop', 'code_for_door', 'code_replaced', 'pay_seller', "
    "'last_day', 'late', 'going_back', 'fee_returned', 'code_locked', "
    "'payment_waits', 'payment_wait_ended', 'payment_came', 'payment_not_found', "
    "'payment_waived', 'money_to_come_back', 'money_said_repaid', 'sealed', "
    "'refused', 'put_back', 'place_out', 'place_back', 'code_for_pick_up', "
    "'code_for_return', 'code_for_hand_on', 'late_to_buyers', 'payment_asked', "
    "'payment_reminder', 'money_to_pay_back', 'place_lost', 'refused_by_buyer', "
    "'sign_in_code', 'password_changed', 'email_not_accepted', 'till_changed', "
    "'phone_on_hold', 'terms_will_change', 'emergency_admin', "
    "'many_parcels'"
    ")"
)
FAILURES = (
    "because IN ("
    "'phone_off', 'wrong_number', 'blocked', 'no_route', 'not_said', 'no_answer', "
    "'no_report', 'no_credit', 'not_allowed', 'unreachable', 'provider_fault'"
    ")"
)
TASKS = (
    "'not_holder', 'grant_reused', 'bad_grant', 'revoked_device', 'device_not_active',"
    " 'wrong_device', 'after_terminal', 'wrong_state', 'bad_time', 'quarantined',"
    " 'unconfirmed', 'contents_unknown', 'sequence_gap', 'missing_events', 'put_back',"
    " 'collected_after_cancel', 'code_locked', 'standing_still', 'phone_on_hold',"
    " 'left_with_parcels', 'rider_silent'"
)
ONE_AT_A_TIME = "'code_locked', 'standing_still'"
NEW_TASK = "'message_not_delivered'"


def upgrade() -> None:
    _message()
    _message_attempt()
    _message_early_report()
    allow_delete("message_early_report")
    _message_route()
    _message_outage()
    _message_preference()
    _tasks(f"{TASKS}, {NEW_TASK}", f"{ONE_AT_A_TIME}, {NEW_TASK}")


def _message() -> None:
    op.create_table('message',
    sa.Column('key', sa.Text(), nullable=False),
    sa.Column('kind', sa.Text(), nullable=False),
    sa.Column('parcel_id', sa.Uuid(), nullable=True),
    sa.Column('also_about', sa.ARRAY(sa.Uuid()), nullable=False),
    sa.Column('seller_id', sa.Uuid(), nullable=True),
    sa.Column('person_id', sa.Uuid(), nullable=True),
    sa.Column('grant_id', sa.Uuid(), nullable=True),
    sa.Column('language', sa.Text(), nullable=False),
    sa.Column('template_version', sa.Integer(), nullable=True),
    sa.Column('fields', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('text', sa.Text(), nullable=True),
    sa.Column('status', sa.Text(), nullable=False),
    sa.Column('unsent', sa.Text(), nullable=True),
    sa.Column('not_before', MOMENT, nullable=False),
    sa.Column('stuck_since', MOMENT, nullable=True),
    sa.Column('delivered_at', MOMENT, nullable=True),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('version', sa.Integer(), nullable=False),
    sa.Column('updated_at', MOMENT, nullable=False),
    sa.Column('created_at', MOMENT, nullable=False),
    sa.CheckConstraint("(status = 'delivered') = (delivered_at IS NOT NULL)", name=op.f('ck_message_delivered')),
    sa.CheckConstraint(KINDS, name=op.f('ck_message_kind')),
    sa.CheckConstraint("kind NOT IN ('code_at_shop', 'code_for_door', 'code_replaced', 'code_for_pick_up', 'code_for_return', 'code_for_hand_on', 'sign_in_code') OR text IS NULL", name=op.f('ck_message_no_code_is_kept')),
    sa.CheckConstraint("language IN ('en', 'sw')", name=op.f('ck_message_language')),
    sa.CheckConstraint("status IN ('waiting', 'accepted', 'delivered', 'not_delivered', 'unknown', 'withdrawn')", name=op.f('ck_message_status')),
    sa.CheckConstraint("unsent IN ('not_needed', 'stopped', 'nobody_to_tell')", name=op.f('ck_message_unsent')),
    sa.ForeignKeyConstraint(['parcel_id'], ['parcel.id'], name=op.f('fk_message_parcel_id_parcel')),
    sa.ForeignKeyConstraint(['person_id'], ['user.id'], name=op.f('fk_message_person_id_user')),
    sa.ForeignKeyConstraint(['seller_id'], ['organisation.id'], name=op.f('fk_message_seller_id_organisation')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_message')),
    sa.UniqueConstraint('key', name=op.f('uq_message_key'))
    )
    op.create_index('ix_message_also_about', 'message', ['also_about'], unique=False, postgresql_using='gin')
    op.create_index(op.f('ix_message_created_at_id'), 'message', ['created_at', 'id'], unique=False)
    op.create_index(op.f('ix_message_grant_id'), 'message', ['grant_id'], unique=False, postgresql_where=sa.text('grant_id IS NOT NULL'))
    op.create_index(op.f('ix_message_parcel_id_created_at_id'), 'message', ['parcel_id', 'created_at', 'id'], unique=False)
    op.create_index(op.f('ix_message_status_created_at_id'), 'message', ['status', 'created_at', 'id'], unique=False)
    op.create_index(op.f('ix_message_stuck_since'), 'message', ['stuck_since'], unique=False, postgresql_where=sa.text('stuck_since IS NOT NULL'))
    allow_insert_update("message")


def _message_attempt() -> None:
    op.create_table('message_attempt',
    sa.Column('message_id', sa.Uuid(), nullable=False),
    sa.Column('number', sa.Integer(), nullable=False),
    sa.Column('provider', sa.Text(), nullable=False),
    sa.Column('reference', sa.Text(), nullable=True),
    sa.Column('number_ends_in', sa.Text(), nullable=True),
    sa.Column('parts', sa.Integer(), nullable=True),
    sa.Column('status', sa.Text(), nullable=False),
    sa.Column('because', sa.Text(), nullable=True),
    sa.Column('started_at', MOMENT, nullable=False),
    sa.Column('answered_at', MOMENT, nullable=True),
    sa.Column('reported_at', MOMENT, nullable=True),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.CheckConstraint(FAILURES, name=op.f('ck_message_attempt_because')),
    sa.CheckConstraint("number_ends_in ~ '^[0-9]{2}$'", name=op.f('ck_message_attempt_number_ends_in')),
    sa.CheckConstraint("status IN ('sending', 'accepted', 'refused', 'delivered', 'failed', 'unknown')", name=op.f('ck_message_attempt_status')),
    sa.ForeignKeyConstraint(['message_id'], ['message.id'], name=op.f('fk_message_attempt_message_id_message')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_message_attempt')),
    sa.UniqueConstraint('message_id', 'number', name=op.f('uq_message_attempt_message_id_number')),
    sa.UniqueConstraint('provider', 'reference', name=op.f('uq_message_attempt_provider_reference'))
    )
    op.create_index(op.f('ix_message_attempt_provider_started_at'), 'message_attempt', ['provider', 'started_at'], unique=False)
    allow_insert_update("message_attempt")


def _message_early_report() -> None:
    op.create_table('message_early_report',
    sa.Column('provider', sa.Text(), nullable=False),
    sa.Column('reference', sa.Text(), nullable=False),
    sa.Column('because', sa.Text(), nullable=True),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('created_at', MOMENT, nullable=False),
    sa.CheckConstraint(FAILURES, name=op.f('ck_message_early_report_because')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_message_early_report')),
    sa.UniqueConstraint('provider', 'reference', name=op.f('uq_message_early_report_provider_reference'))
    )
    op.create_index(op.f('ix_message_early_report_created_at'), 'message_early_report', ['created_at'], unique=False)
    allow_insert_update("message_early_report")


def _message_route() -> None:
    op.create_table('message_route',
    sa.Column('provider', sa.Text(), nullable=False),
    sa.Column('faults', sa.Integer(), nullable=False),
    sa.Column('rests_until', MOMENT, nullable=True),
    sa.Column('distrusted_until', MOMENT, nullable=True),
    sa.Column('because', sa.Text(), nullable=True),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('updated_at', MOMENT, nullable=False),
    sa.Column('created_at', MOMENT, nullable=False),
    sa.CheckConstraint(FAILURES, name=op.f('ck_message_route_because')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_message_route')),
    sa.UniqueConstraint('provider', name=op.f('uq_message_route_provider'))
    )
    allow_insert_update("message_route")


def _message_outage() -> None:
    op.create_table('message_outage',
    sa.Column('began_at', MOMENT, nullable=False),
    sa.Column('ended_at', MOMENT, nullable=True),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('created_at', MOMENT, nullable=False),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_message_outage'))
    )
    op.create_index(op.f('ix_message_outage_created_at'), 'message_outage', ['created_at'], unique=False)
    op.create_index('uq_message_outage_going_on', 'message_outage', [sa.literal_column('(ended_at IS NULL)')], unique=True, postgresql_where=sa.text('ended_at IS NULL'))
    allow_insert_update("message_outage")


def _message_preference() -> None:
    op.create_table('message_preference',
    sa.Column('phone', sa.Text(), nullable=False),
    sa.Column('language', sa.Text(), nullable=False),
    sa.Column('stopped', sa.ARRAY(sa.Text()), nullable=False),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('updated_at', MOMENT, nullable=False),
    sa.Column('created_at', MOMENT, nullable=False),
    sa.CheckConstraint("language IN ('en', 'sw')", name=op.f('ck_message_preference_language')),
    sa.CheckConstraint("stopped <@ ARRAY['coming', 'last_day', 'late']", name=op.f('ck_message_preference_stopped')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_message_preference')),
    sa.UniqueConstraint('phone', name=op.f('uq_message_preference_phone'))
    )
    allow_insert_update("message_preference")


def _tasks(kinds: str, one_at_a_time: str) -> None:
    name = op.f("ck_custody_exception_kind")
    op.drop_constraint(name, "custody_exception", type_="check")
    op.create_check_constraint(name, "custody_exception", f"kind IN ({kinds})")
    op.drop_index("uq_custody_exception_one_task", table_name="custody_exception")
    op.create_index(
        "uq_custody_exception_one_task",
        "custody_exception",
        ["parcel_id", "kind"],
        unique=True,
        postgresql_where=sa.text(f"status <> 'resolved' AND kind IN ({one_at_a_time})"),
    )


def downgrade() -> None:
    op.execute(f"DELETE FROM custody_exception WHERE kind = {NEW_TASK}")
    _tasks(TASKS, ONE_AT_A_TIME)
    for table in (
        "message_attempt",
        "message",
        "message_early_report",
        "message_route",
        "message_outage",
        "message_preference",
    ):
        op.drop_table(table)
