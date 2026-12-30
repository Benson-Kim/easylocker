"""Our fee for a booking: bills, payments, what a provider said about them, and what finance has to
look at

Revision ID: 0050
Revises: 0034
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

from app.shared.table_access import allow_insert_update, make_append_only

revision = "0050"
down_revision = "0034"
branch_labels = None
depends_on = None

MOMENT = sa.DateTime(timezone=True)
AMOUNT = sa.Numeric(precision=12, scale=2)

NEVER_MORE_THAN_CAME = """
CREATE FUNCTION refund_never_more_than_came() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE
    original payment%ROWTYPE;
    returned numeric;
BEGIN
    SELECT * INTO original FROM payment WHERE id = NEW.refund_of_id FOR UPDATE;
    SELECT coalesce(sum(amount), 0) INTO returned FROM payment
    WHERE refund_of_id = NEW.refund_of_id AND status NOT IN ('failed', 'cancelled', 'expired');
    IF original.direction <> 'in' OR original.currency <> NEW.currency
        OR returned > coalesce(original.confirmed_amount, original.amount)
    THEN
        RAISE EXCEPTION 'more would go back than came' USING ERRCODE = 'check_violation';
    END IF;
    IF NEW.payer_phone IS DISTINCT FROM original.payer_phone THEN
        RAISE EXCEPTION 'a refund goes to the number that paid' USING ERRCODE = 'check_violation';
    END IF;
    RETURN NULL;
END $$
"""
CHECKED_FOR_EACH_REFUND = """
CREATE TRIGGER refund_never_more_than_came AFTER INSERT OR UPDATE OF amount, payer_phone, refund_of_id
ON payment FOR EACH ROW WHEN (NEW.kind = 'refund')
EXECUTE FUNCTION refund_never_more_than_came()
"""


def upgrade() -> None:
    op.add_column("parcel", sa.Column("asked", AMOUNT, nullable=True))
    op.create_check_constraint(op.f("ck_parcel_asked"), "parcel", "asked >= 0")
    op.create_table('fee_bill',
    sa.Column('seller_organisation_id', sa.Uuid(), nullable=False),
    sa.Column('reference', sa.Text(), nullable=False),
    sa.Column('amount', AMOUNT, nullable=False),
    sa.Column('currency', sa.CHAR(length=3), nullable=False),
    sa.Column('status', sa.Text(), nullable=False),
    sa.Column('asked_by_id', sa.Uuid(), nullable=True),
    sa.Column('paid_by_payment_id', sa.Uuid(), nullable=True),
    sa.Column('ended_at', MOMENT, nullable=True),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('updated_at', MOMENT, nullable=False),
    sa.Column('created_at', MOMENT, nullable=False),
    sa.CheckConstraint("(status = 'open') = (ended_at IS NULL) AND (status = 'paid') = (paid_by_payment_id IS NOT NULL)", name=op.f('ck_fee_bill_ended')),
    sa.CheckConstraint("reference ~ '^[1-9][0-9]{9}$'", name=op.f('ck_fee_bill_reference')),
    sa.CheckConstraint("status IN ('open', 'paid', 'closed')", name=op.f('ck_fee_bill_status')),
    sa.CheckConstraint('amount > 0', name=op.f('ck_fee_bill_amount')),
    sa.ForeignKeyConstraint(['asked_by_id'], ['user.id'], name=op.f('fk_fee_bill_asked_by_id_user')),
    sa.ForeignKeyConstraint(['seller_organisation_id'], ['organisation.id'], name=op.f('fk_fee_bill_seller_organisation_id_organisation')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_fee_bill')),
    sa.UniqueConstraint('paid_by_payment_id', name=op.f('uq_fee_bill_paid_by_payment_id')),
    sa.UniqueConstraint('reference', name=op.f('uq_fee_bill_reference')),
    )
    op.create_index(op.f('ix_fee_bill_seller_organisation_id_created_at_id'), 'fee_bill', ['seller_organisation_id', 'created_at', 'id'], unique=False)
    op.create_table('payment',
    sa.Column('seller_organisation_id', sa.Uuid(), nullable=False),
    sa.Column('subject_kind', sa.Text(), nullable=False),
    sa.Column('subject_id', sa.Uuid(), nullable=False),
    sa.Column('direction', sa.Text(), nullable=False),
    sa.Column('kind', sa.Text(), nullable=False),
    sa.Column('amount', AMOUNT, nullable=False),
    sa.Column('currency', sa.CHAR(length=3), nullable=False),
    sa.Column('method', sa.Text(), nullable=False),
    sa.Column('provider', sa.Text(), nullable=False),
    sa.Column('idempotency_key', sa.Text(), nullable=False),
    sa.Column('payer_phone', sa.Text(), nullable=True),
    sa.Column('payee_phone', sa.Text(), nullable=True),
    sa.Column('account_reference', sa.Text(), nullable=True),
    sa.Column('refund_of_id', sa.Uuid(), nullable=True),
    sa.Column('status', sa.Text(), nullable=False),
    sa.Column('failed_because', sa.Text(), nullable=True),
    sa.Column('prompt_sent_at', MOMENT, nullable=True),
    sa.Column('prompt_reference', sa.Text(), nullable=True),
    sa.Column('first_heard_at', MOMENT, nullable=True),
    sa.Column('unknown_since', MOMENT, nullable=True),
    sa.Column('settled_at', MOMENT, nullable=True),
    sa.Column('confirmed_at', MOMENT, nullable=True),
    sa.Column('reported_amount', AMOUNT, nullable=True),
    sa.Column('reported_currency', sa.CHAR(length=3), nullable=True),
    sa.Column('reported_receipt', sa.Text(), nullable=True),
    sa.Column('confirmed_amount', AMOUNT, nullable=True),
    sa.Column('confirmed_currency', sa.CHAR(length=3), nullable=True),
    sa.Column('confirmed_receipt', sa.Text(), nullable=True),
    sa.Column('paid_but_unsettled', sa.Boolean(), nullable=False),
    sa.Column('held_amount', AMOUNT, nullable=True),
    sa.Column('held_currency', sa.CHAR(length=3), nullable=True),
    sa.Column('query_due', sa.Boolean(), nullable=False),
    sa.Column('queries_asked', sa.Integer(), nullable=False),
    sa.Column('next_query_at', MOMENT, nullable=True),
    sa.Column('cases_raised', postgresql.ARRAY(sa.Text()), nullable=False),
    sa.Column('returns_held_money', sa.Boolean(), nullable=False),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('version', sa.Integer(), nullable=False),
    sa.Column('updated_at', MOMENT, nullable=False),
    sa.Column('created_at', MOMENT, nullable=False),
    sa.CheckConstraint("(direction = 'out') = (kind IN ('refund', 'compensation')) AND (kind = 'refund') = (refund_of_id IS NOT NULL) AND (kind = 'compensation') = (payee_phone IS NOT NULL)", name=op.f('ck_payment_only_refunds_and_claims_go_out')),
    sa.CheckConstraint("direction IN ('in', 'out')", name=op.f('ck_payment_direction')),
    sa.CheckConstraint("failed_because IN ('not_enough_money', 'wrong_pin', 'over_a_limit', 'phone_not_reached', 'not_answered', 'cancelled_by_payer', 'too_soon_again', 'provider_down', 'not_said')", name=op.f('ck_payment_failed_because')),
    sa.CheckConstraint("kind IN ('carriage', 'storage_extension', 'subscription', 'site_rent', 'penalty', 'refund', 'compensation')", name=op.f('ck_payment_kind')),
    sa.CheckConstraint("method IN ('mpesa_stk', 'mpesa_paybill', 'mpesa_payout', 'bank_transfer', 'card')", name=op.f('ck_payment_method')),
    sa.CheckConstraint("status IN ('pending', 'unknown', 'paid', 'failed', 'cancelled', 'expired', 'partially_refunded', 'refunded')", name=op.f('ck_payment_status')),
    sa.CheckConstraint("subject_kind IN ('parcel', 'storage_extension', 'invoice', 'fee_bill', 'fee_topup', 'claim')", name=op.f('ck_payment_subject_kind')),
    sa.CheckConstraint('amount > 0', name=op.f('ck_payment_amount')),
    sa.CheckConstraint('num_nulls(reported_amount, reported_currency) IN (0, 2) AND num_nulls(confirmed_amount, confirmed_currency) IN (0, 2) AND num_nulls(held_amount, held_currency) IN (0, 2)', name=op.f('ck_payment_amounts_have_a_currency')),
    sa.ForeignKeyConstraint(['refund_of_id'], ['payment.id'], name=op.f('fk_payment_refund_of_id_payment')),
    sa.ForeignKeyConstraint(['seller_organisation_id'], ['organisation.id'], name=op.f('fk_payment_seller_organisation_id_organisation')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_payment')),
    sa.UniqueConstraint('idempotency_key', name=op.f('uq_payment_idempotency_key')),
    sa.UniqueConstraint('provider', 'prompt_reference', name=op.f('uq_payment_provider_prompt_reference')),
    )
    op.create_index('ix_payment_open', 'payment', ['created_at', 'id'], unique=False, postgresql_where=sa.text("status IN ('pending', 'unknown')"))
    op.create_index('ix_payment_query_due', 'payment', ['next_query_at'], unique=False, postgresql_where=sa.text('query_due'))
    op.create_index(op.f('ix_payment_provider_confirmed_at'), 'payment', ['provider', 'confirmed_at'], unique=False)
    op.create_index('ix_payment_statement', 'payment', ['seller_organisation_id', 'confirmed_at'], unique=False)
    op.create_index(op.f('ix_payment_refund_of_id'), 'payment', ['refund_of_id'], unique=False)
    op.create_index(op.f('ix_payment_subject_kind_subject_id'), 'payment', ['subject_kind', 'subject_id'], unique=False)
    op.create_index('uq_payment_confirmed_receipt', 'payment', ['provider', 'direction', 'confirmed_receipt'], unique=True, postgresql_where=sa.text('confirmed_receipt IS NOT NULL'))
    op.create_index('uq_payment_one_prompt', 'payment', ['subject_kind', 'subject_id'], unique=True, postgresql_where=sa.text("direction = 'in' AND method = 'mpesa_stk' AND (status IN ('pending', 'unknown') OR paid_but_unsettled)"))
    op.create_foreign_key(
        'fk_fee_bill_paid_by_payment_id_payment', 'fee_bill', 'payment', ['paid_by_payment_id'], ['id']
    )
    op.create_table('finance_case',
    sa.Column('payment_id', sa.Uuid(), nullable=False),
    sa.Column('reason', sa.Text(), nullable=False),
    sa.Column('due_at', MOMENT, nullable=False),
    sa.Column('closed_at', MOMENT, nullable=True),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('updated_at', MOMENT, nullable=False),
    sa.Column('created_at', MOMENT, nullable=False),
    sa.CheckConstraint("reason IN ('unresolved', 'amount_not_confirmed', 'paid_after_closing', 'paid_twice', 'receipt_conflict', 'over_refunded', 'contradicted', 'paid_for_nothing')", name=op.f('ck_finance_case_reason')),
    sa.ForeignKeyConstraint(['payment_id'], ['payment.id'], name=op.f('fk_finance_case_payment_id_payment')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_finance_case')),
    sa.UniqueConstraint('payment_id', 'reason', name=op.f('uq_finance_case_payment_id_reason'))
    )
    op.create_index('ix_finance_case_open', 'finance_case', ['due_at', 'id'], unique=False, postgresql_where=sa.text('closed_at IS NULL'))
    op.create_table('payment_event',
    sa.Column('payment_id', sa.Uuid(), nullable=True),
    sa.Column('provider', sa.Text(), nullable=False),
    sa.Column('provider_event_id', sa.Text(), nullable=False),
    sa.Column('prompt_reference', sa.Text(), nullable=False),
    sa.Column('verdict', sa.Text(), nullable=False),
    sa.Column('amount', AMOUNT, nullable=True),
    sa.Column('currency', sa.CHAR(length=3), nullable=True),
    sa.Column('receipt', sa.Text(), nullable=True),
    sa.Column('typed_account', sa.Text(), nullable=True),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('created_at', MOMENT, nullable=False),
    sa.CheckConstraint("verdict IN ('paid', 'failed', 'cancelled', 'expired', 'undecided')", name=op.f('ck_payment_event_verdict')),
    sa.ForeignKeyConstraint(['payment_id'], ['payment.id'], name=op.f('fk_payment_event_payment_id_payment')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_payment_event')),
    sa.UniqueConstraint('provider', 'provider_event_id', name=op.f('uq_payment_event_provider_provider_event_id')),
    )
    op.create_index(op.f('ix_payment_event_payment_id'), 'payment_event', ['payment_id'], unique=False)
    op.create_index(op.f('ix_payment_event_provider_prompt_reference'), 'payment_event', ['provider', 'prompt_reference'], unique=False)
    op.create_index('ix_payment_event_unmatched', 'payment_event', ['created_at', 'id'], unique=False, postgresql_where=sa.text('payment_id IS NULL'))
    op.create_table('payment_query',
    sa.Column('payment_id', sa.Uuid(), nullable=False),
    sa.Column('provider', sa.Text(), nullable=False),
    sa.Column('answered_at', MOMENT, nullable=True),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('updated_at', MOMENT, nullable=False),
    sa.Column('created_at', MOMENT, nullable=False),
    sa.ForeignKeyConstraint(['payment_id'], ['payment.id'], name=op.f('fk_payment_query_payment_id_payment')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_payment_query'))
    )
    op.create_index(op.f('ix_payment_query_payment_id'), 'payment_query', ['payment_id'], unique=False)
    op.create_index(op.f('ix_payment_query_provider_created_at'), 'payment_query', ['provider', 'created_at'], unique=False)
    op.create_table('fee_bill_line',
    sa.Column('seller_organisation_id', sa.Uuid(), nullable=False),
    sa.Column('fee_bill_id', sa.Uuid(), nullable=False),
    sa.Column('parcel_id', sa.Uuid(), nullable=False),
    sa.Column('amount', AMOUNT, nullable=False),
    sa.Column('is_held', sa.Boolean(), nullable=False),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('updated_at', MOMENT, nullable=False),
    sa.Column('created_at', MOMENT, nullable=False),
    sa.CheckConstraint('amount > 0', name=op.f('ck_fee_bill_line_amount')),
    sa.ForeignKeyConstraint(['fee_bill_id'], ['fee_bill.id'], name=op.f('fk_fee_bill_line_fee_bill_id_fee_bill')),
    sa.ForeignKeyConstraint(['parcel_id'], ['parcel.id'], name=op.f('fk_fee_bill_line_parcel_id_parcel')),
    sa.ForeignKeyConstraint(['seller_organisation_id'], ['organisation.id'], name=op.f('fk_fee_bill_line_seller_organisation_id_organisation')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_fee_bill_line')),
    sa.UniqueConstraint('fee_bill_id', 'parcel_id', name=op.f('uq_fee_bill_line_fee_bill_id_parcel_id')),
    )
    op.create_index('uq_fee_bill_line_held', 'fee_bill_line', ['parcel_id'], unique=True, postgresql_where=sa.text('is_held'))

    op.create_table(
        "fee_bill_part",
        sa.Column("fee_bill_line_id", sa.Uuid(), nullable=False),
        sa.Column("place", sa.Integer(), nullable=False),
        sa.Column("label", sa.Text(), nullable=False),
        sa.Column("amount", AMOUNT, nullable=False),
        sa.Column("payee_organisation_id", sa.Uuid(), nullable=False),
        sa.Column("taken_as", sa.Text(), nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("created_at", MOMENT, nullable=False),
        sa.CheckConstraint("amount >= 0", name=op.f("ck_fee_bill_part_amount")),
        sa.CheckConstraint(
            "taken_as IN ('ours', 'for_the_carrier', 'not_said')",
            name=op.f("ck_fee_bill_part_taken_as"),
        ),
        sa.ForeignKeyConstraint(
            ["fee_bill_line_id"],
            ["fee_bill_line.id"],
            name=op.f("fk_fee_bill_part_fee_bill_line_id_fee_bill_line"),
        ),
        sa.ForeignKeyConstraint(
            ["payee_organisation_id"],
            ["organisation.id"],
            name=op.f("fk_fee_bill_part_payee_organisation_id_organisation"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_fee_bill_part")),
        sa.UniqueConstraint(
            "fee_bill_line_id", "place", name=op.f("uq_fee_bill_part_fee_bill_line_id_place")
        ),
    )
    op.create_index(
        op.f("ix_fee_bill_part_payee_organisation_id"), "fee_bill_part", ["payee_organisation_id"]
    )
    op.create_table('provider_sweep',
    sa.Column('provider', sa.Text(), nullable=False),
    sa.Column('since', MOMENT, nullable=False),
    sa.Column('finished_at', MOMENT, nullable=True),
    sa.Column('failed_at', MOMENT, nullable=True),
    sa.Column('lines', sa.Integer(), nullable=True),
    sa.Column('new_lines', sa.Integer(), nullable=True),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('updated_at', MOMENT, nullable=False),
    sa.Column('created_at', MOMENT, nullable=False),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_provider_sweep'))
    )
    op.create_index(op.f('ix_provider_sweep_provider_created_at'), 'provider_sweep', ['provider', 'created_at'], unique=False)
    op.create_table('received_money',
    sa.Column('provider', sa.Text(), nullable=False),
    sa.Column('receipt', sa.Text(), nullable=False),
    sa.Column('amount', AMOUNT, nullable=False),
    sa.Column('currency', sa.CHAR(length=3), nullable=False),
    sa.Column('typed_account', sa.Text(), nullable=False),
    sa.Column('happened_at', MOMENT, nullable=True),
    sa.Column('listed_at', MOMENT, nullable=True),
    sa.Column('looked_at', MOMENT, nullable=True),
    sa.Column('payment_id', sa.Uuid(), nullable=True),
    sa.Column('ended_at', MOMENT, nullable=True),
    sa.Column('ended_by_id', sa.Uuid(), nullable=True),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('updated_at', MOMENT, nullable=False),
    sa.Column('created_at', MOMENT, nullable=False),
    sa.CheckConstraint('amount > 0', name=op.f('ck_received_money_amount')),
    sa.CheckConstraint('ended_at IS NULL OR ended_by_id IS NOT NULL', name=op.f('ck_received_money_ended_by_a_person')),
    sa.ForeignKeyConstraint(['ended_by_id'], ['user.id'], name=op.f('fk_received_money_ended_by_id_user')),
    sa.ForeignKeyConstraint(['payment_id'], ['payment.id'], name=op.f('fk_received_money_payment_id_payment')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_received_money')),
    sa.UniqueConstraint('provider', 'receipt', name=op.f('uq_received_money_provider_receipt'))
    )
    op.create_index('ix_received_money_nobodys', 'received_money', ['created_at', 'id'], unique=False, postgresql_where=sa.text('payment_id IS NULL AND ended_at IS NULL'))
    op.create_index(op.f('ix_received_money_payment_id'), 'received_money', ['payment_id'], unique=False)
    op.create_index(op.f('ix_received_money_provider_listed_at'), 'received_money', ['provider', 'listed_at'], unique=False)
    op.create_index('ix_received_money_to_place', 'received_money', ['created_at', 'id'], unique=False, postgresql_where=sa.text('listed_at IS NOT NULL AND looked_at IS NULL'))
    op.create_table('refund_order',
    sa.Column('payment_id', sa.Uuid(), nullable=True),
    sa.Column('received_money_id', sa.Uuid(), nullable=True),
    sa.Column('parcel_id', sa.Uuid(), nullable=True),
    sa.Column('follows_id', sa.Uuid(), nullable=True),
    sa.Column('claim_id', sa.Uuid(), nullable=True),
    sa.Column('amount', AMOUNT, nullable=False),
    sa.Column('currency', sa.CHAR(length=3), nullable=False),
    sa.Column('reason', sa.Text(), nullable=False),
    sa.Column('way', sa.Text(), nullable=False),
    sa.Column('standing', sa.Text(), nullable=False),
    sa.Column('asked_by_id', sa.Uuid(), nullable=True),
    sa.Column('decided_by_id', sa.Uuid(), nullable=True),
    sa.Column('decided_at', MOMENT, nullable=True),
    sa.Column('returned_by_id', sa.Uuid(), nullable=True),
    sa.Column('receipt', sa.Text(), nullable=True),
    sa.Column('ended_at', MOMENT, nullable=True),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('updated_at', MOMENT, nullable=False),
    sa.Column('created_at', MOMENT, nullable=False),
    sa.CheckConstraint("(standing = 'done') = (receipt IS NOT NULL)", name=op.f('ck_refund_order_done_with_a_receipt')),
    sa.CheckConstraint("asked_by_id <> decided_by_id OR standing = 'declined'", name=op.f('ck_refund_order_two_people')),
    sa.CheckConstraint("asked_by_id IS NOT NULL OR reason = 'cancelled'", name=op.f('ck_refund_order_the_system_returns_cancelled')),
    sa.CheckConstraint("reason IN ('cancelled', 'paid_twice', 'came_for_nothing', 'fits_no_bill', 'service_failed')", name=op.f('ck_refund_order_reason')),
    sa.CheckConstraint("standing IN ('waits_for_second', 'due', 'done', 'declined', 'failed')", name=op.f('ck_refund_order_standing')),
    sa.CheckConstraint("way IN ('provider', 'by_hand')", name=op.f('ck_refund_order_way')),
    sa.CheckConstraint('amount > 0', name=op.f('ck_refund_order_amount')),
    sa.CheckConstraint('num_nonnulls(payment_id, received_money_id) = 1', name=op.f('ck_refund_order_of_one_thing')),
    sa.ForeignKeyConstraint(['asked_by_id'], ['user.id'], name=op.f('fk_refund_order_asked_by_id_user')),
    sa.ForeignKeyConstraint(['follows_id'], ['refund_order.id'], name=op.f('fk_refund_order_follows_id_refund_order')),
    sa.ForeignKeyConstraint(['decided_by_id'], ['user.id'], name=op.f('fk_refund_order_decided_by_id_user')),
    sa.ForeignKeyConstraint(['parcel_id'], ['parcel.id'], name=op.f('fk_refund_order_parcel_id_parcel')),
    sa.ForeignKeyConstraint(['payment_id'], ['payment.id'], name=op.f('fk_refund_order_payment_id_payment')),
    sa.ForeignKeyConstraint(['received_money_id'], ['received_money.id'], name=op.f('fk_refund_order_received_money_id_received_money')),
    sa.ForeignKeyConstraint(['returned_by_id'], ['user.id'], name=op.f('fk_refund_order_returned_by_id_user')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_refund_order'))
    )
    op.create_index('ix_refund_order_open', 'refund_order', ['created_at', 'id'], unique=False, postgresql_where=sa.text('ended_at IS NULL'))
    op.create_index(op.f('ix_refund_order_asked_by_id_created_at'), 'refund_order', ['asked_by_id', 'created_at'], unique=False)
    op.create_index(op.f('ix_refund_order_parcel_id'), 'refund_order', ['parcel_id'], unique=False)
    op.create_index(op.f('ix_refund_order_payment_id'), 'refund_order', ['payment_id'], unique=False)
    op.create_index('uq_refund_order_receipt', 'refund_order', ['receipt'], unique=True, postgresql_where=sa.text('receipt IS NOT NULL'))
    op.create_index('uq_refund_order_received_money', 'refund_order', ['received_money_id'], unique=True, postgresql_where=sa.text("received_money_id IS NOT NULL AND standing NOT IN ('declined', 'failed')"))
    op.create_table('payout_number',
    sa.Column('seller_organisation_id', sa.Uuid(), nullable=False),
    sa.Column('version', sa.Integer(), nullable=False),
    sa.Column('phone', sa.Text(), nullable=False),
    sa.Column('registered_name', sa.Text(), nullable=False),
    sa.Column('set_by_id', sa.Uuid(), nullable=True),
    sa.Column('ended_at', MOMENT, nullable=True),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('updated_at', MOMENT, nullable=False),
    sa.Column('created_at', MOMENT, nullable=False),
    sa.CheckConstraint("phone ~ '^[+]254[0-9]{9}$'", name=op.f('ck_payout_number_phone')),
    sa.ForeignKeyConstraint(['seller_organisation_id'], ['organisation.id'], name=op.f('fk_payout_number_seller_organisation_id_organisation')),
    sa.ForeignKeyConstraint(['set_by_id'], ['user.id'], name=op.f('fk_payout_number_set_by_id_user')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_payout_number')),
    sa.UniqueConstraint('seller_organisation_id', 'version', name=op.f('uq_payout_number_seller_organisation_id_version')),
    )
    op.create_index('uq_payout_number_current', 'payout_number', ['seller_organisation_id'], unique=True, postgresql_where=sa.text('ended_at IS NULL'))
    op.create_table('payout_order',
    sa.Column('seller_organisation_id', sa.Uuid(), nullable=False),
    sa.Column('claim_id', sa.Uuid(), nullable=False),
    sa.Column('parcel_id', sa.Uuid(), nullable=False),
    sa.Column('payout_number_id', sa.Uuid(), nullable=False),
    sa.Column('amount', AMOUNT, nullable=False),
    sa.Column('currency', sa.CHAR(length=3), nullable=False),
    sa.Column('way', sa.Text(), nullable=False),
    sa.Column('standing', sa.Text(), nullable=False),
    sa.Column('asked_by_id', sa.Uuid(), nullable=True),
    sa.Column('decided_by_id', sa.Uuid(), nullable=True),
    sa.Column('decided_at', MOMENT, nullable=True),
    sa.Column('returned_by_id', sa.Uuid(), nullable=True),
    sa.Column('receipt', sa.Text(), nullable=True),
    sa.Column('ended_at', MOMENT, nullable=True),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('updated_at', MOMENT, nullable=False),
    sa.Column('created_at', MOMENT, nullable=False),
    sa.CheckConstraint("(standing = 'done') = (receipt IS NOT NULL)", name=op.f('ck_payout_order_done_with_a_receipt')),
    sa.CheckConstraint("asked_by_id <> decided_by_id OR standing = 'declined'", name=op.f('ck_payout_order_two_people')),
    sa.CheckConstraint("standing IN ('waits_for_second', 'due', 'done', 'declined', 'failed')", name=op.f('ck_payout_order_standing')),
    sa.CheckConstraint("way IN ('provider', 'by_hand')", name=op.f('ck_payout_order_way')),
    sa.CheckConstraint('amount > 0', name=op.f('ck_payout_order_amount')),
    sa.ForeignKeyConstraint(['asked_by_id'], ['user.id'], name=op.f('fk_payout_order_asked_by_id_user')),
    sa.ForeignKeyConstraint(['decided_by_id'], ['user.id'], name=op.f('fk_payout_order_decided_by_id_user')),
    sa.ForeignKeyConstraint(['parcel_id'], ['parcel.id'], name=op.f('fk_payout_order_parcel_id_parcel')),
    sa.ForeignKeyConstraint(['payout_number_id'], ['payout_number.id'], name=op.f('fk_payout_order_payout_number_id_payout_number')),
    sa.ForeignKeyConstraint(['returned_by_id'], ['user.id'], name=op.f('fk_payout_order_returned_by_id_user')),
    sa.ForeignKeyConstraint(['seller_organisation_id'], ['organisation.id'], name=op.f('fk_payout_order_seller_organisation_id_organisation')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_payout_order')),
    )
    op.create_index('ix_payout_order_open', 'payout_order', ['created_at', 'id'], unique=False, postgresql_where=sa.text('ended_at IS NULL'))
    op.create_index(op.f('ix_payout_order_seller_organisation_id_created_at'), 'payout_order', ['seller_organisation_id', 'created_at'], unique=False)
    op.create_index('uq_payout_order_claim', 'payout_order', ['claim_id'], unique=True, postgresql_where=sa.text("standing NOT IN ('declined', 'failed')"))
    op.create_index('uq_payout_order_receipt', 'payout_order', ['receipt'], unique=True, postgresql_where=sa.text('receipt IS NOT NULL'))
    op.create_table('daily_match',
    sa.Column('provider', sa.Text(), nullable=False),
    sa.Column('day', sa.Date(), nullable=False),
    sa.Column('is_whole', sa.Boolean(), nullable=False),
    sa.Column('lines', sa.Integer(), nullable=False),
    sa.Column('lines_total', AMOUNT, nullable=False),
    sa.Column('payments', sa.Integer(), nullable=False),
    sa.Column('payments_total', AMOUNT, nullable=False),
    sa.Column('refunds', sa.Integer(), nullable=False),
    sa.Column('refunds_total', AMOUNT, nullable=False),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('updated_at', MOMENT, nullable=False),
    sa.Column('created_at', MOMENT, nullable=False),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_daily_match')),
    sa.UniqueConstraint('provider', 'day', name=op.f('uq_daily_match_provider_day'))
    )
    op.create_table('portal_statement',
    sa.Column('provider', sa.Text(), nullable=False),
    sa.Column('month', sa.Date(), nullable=False),
    sa.Column('sha256', sa.Text(), nullable=False),
    sa.Column('lines', sa.Integer(), nullable=False),
    sa.Column('repeated', sa.Integer(), nullable=False),
    sa.Column('not_completed', sa.Integer(), nullable=False),
    sa.Column('is_unbroken', sa.Boolean(), nullable=False),
    sa.Column('begins_at', MOMENT, nullable=False),
    sa.Column('ends_at', MOMENT, nullable=False),
    sa.Column('read_by_id', sa.Uuid(), nullable=True),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('created_at', MOMENT, nullable=False),
    sa.ForeignKeyConstraint(['read_by_id'], ['user.id'], name=op.f('fk_portal_statement_read_by_id_user')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_portal_statement')),
    sa.UniqueConstraint('provider', 'sha256', name=op.f('uq_portal_statement_provider_sha256')),
    )
    op.create_table('portal_line',
    sa.Column('portal_statement_id', sa.Uuid(), nullable=False),
    sa.Column('provider', sa.Text(), nullable=False),
    sa.Column('receipt', sa.Text(), nullable=False),
    sa.Column('at', MOMENT, nullable=False),
    sa.Column('amount', AMOUNT, nullable=False),
    sa.Column('currency', sa.CHAR(length=3), nullable=False),
    sa.Column('is_out', sa.Boolean(), nullable=False),
    sa.Column('kind', sa.Text(), nullable=False),
    sa.Column('about_receipt', sa.Text(), nullable=True),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('created_at', MOMENT, nullable=False),
    sa.CheckConstraint("kind IN ('payment', 'reversal', 'charge', 'other')", name=op.f('ck_portal_line_kind')),
    sa.CheckConstraint('amount > 0', name=op.f('ck_portal_line_amount')),
    sa.ForeignKeyConstraint(['portal_statement_id'], ['portal_statement.id'], name=op.f('fk_portal_line_portal_statement_id_portal_statement')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_portal_line')),
    sa.UniqueConstraint('provider', 'receipt', 'is_out', 'kind', name=op.f('uq_portal_line_provider_receipt_is_out_kind')),
    )
    op.create_index(op.f('ix_portal_line_about_receipt'), 'portal_line', ['about_receipt'], unique=False)
    op.create_index(op.f('ix_portal_line_portal_statement_id'), 'portal_line', ['portal_statement_id'], unique=False)
    op.create_table('match_difference',
    sa.Column('daily_match_id', sa.Uuid(), nullable=True),
    sa.Column('kind', sa.Text(), nullable=False),
    sa.Column('payment_id', sa.Uuid(), nullable=True),
    sa.Column('received_money_id', sa.Uuid(), nullable=True),
    sa.Column('refund_order_id', sa.Uuid(), nullable=True),
    sa.Column('payout_order_id', sa.Uuid(), nullable=True),
    sa.Column('portal_line_id', sa.Uuid(), nullable=True),
    sa.Column('ours', AMOUNT, nullable=True),
    sa.Column('theirs', AMOUNT, nullable=True),
    sa.Column('currency', sa.CHAR(length=3), nullable=False),
    sa.Column('due_at', MOMENT, nullable=False),
    sa.Column('finding', sa.Text(), nullable=True),
    sa.Column('found_by_id', sa.Uuid(), nullable=True),
    sa.Column('found_at', MOMENT, nullable=True),
    sa.Column('closed_at', MOMENT, nullable=True),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('updated_at', MOMENT, nullable=False),
    sa.Column('created_at', MOMENT, nullable=False),
    sa.CheckConstraint("finding IN ('explained', 'wrong')", name=op.f('ck_match_difference_finding')),
    sa.CheckConstraint("kind IN ('refund_by_hand', 'payout_by_hand', 'gone_without_us', 'only_ours', 'other_amount', 'came_without_us', 'only_theirs')", name=op.f('ck_match_difference_kind')),
    sa.CheckConstraint('num_nonnulls(payment_id, received_money_id, refund_order_id, payout_order_id, portal_line_id) = 1', name=op.f('ck_match_difference_of_one_thing')),
    sa.CheckConstraint('num_nulls(finding, found_by_id, found_at) IN (0, 3)', name=op.f('ck_match_difference_who_looked')),
    sa.ForeignKeyConstraint(['daily_match_id'], ['daily_match.id'], name=op.f('fk_match_difference_daily_match_id_daily_match')),
    sa.ForeignKeyConstraint(['found_by_id'], ['user.id'], name=op.f('fk_match_difference_found_by_id_user')),
    sa.ForeignKeyConstraint(['payment_id'], ['payment.id'], name=op.f('fk_match_difference_payment_id_payment')),
    sa.ForeignKeyConstraint(['received_money_id'], ['received_money.id'], name=op.f('fk_match_difference_received_money_id_received_money')),
    sa.ForeignKeyConstraint(['refund_order_id'], ['refund_order.id'], name=op.f('fk_match_difference_refund_order_id_refund_order')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_match_difference')),
    sa.UniqueConstraint('kind', 'payment_id', name=op.f('uq_match_difference_kind_payment_id')),
    sa.UniqueConstraint('kind', 'received_money_id', name=op.f('uq_match_difference_kind_received_money_id')),
    sa.ForeignKeyConstraint(['payout_order_id'], ['payout_order.id'], name=op.f('fk_match_difference_payout_order_id_payout_order')),
    sa.CheckConstraint('(daily_match_id IS NULL) = (portal_line_id IS NOT NULL)', name=op.f('ck_match_difference_found_by_one')),
    sa.ForeignKeyConstraint(['portal_line_id'], ['portal_line.id'], name=op.f('fk_match_difference_portal_line_id_portal_line')),
    sa.UniqueConstraint('kind', 'portal_line_id', name=op.f('uq_match_difference_kind_portal_line_id')),
    sa.UniqueConstraint('kind', 'payout_order_id', name=op.f('uq_match_difference_kind_payout_order_id')),
    sa.UniqueConstraint('kind', 'refund_order_id', name=op.f('uq_match_difference_kind_refund_order_id'))
    )
    op.create_index(op.f('ix_match_difference_daily_match_id'), 'match_difference', ['daily_match_id'], unique=False)
    op.create_index('ix_match_difference_open', 'match_difference', ['created_at', 'id'], unique=False, postgresql_where=sa.text('closed_at IS NULL'))
    for table in ("fee_bill", "fee_bill_line", "payment", "payment_query", "finance_case", "received_money", "provider_sweep", "refund_order", "daily_match", "match_difference", "payout_number", "payout_order"):
        allow_insert_update(table)
    make_append_only("payment_event")
    make_append_only("fee_bill_part")
    make_append_only("portal_statement")
    make_append_only("portal_line")
    op.execute(NEVER_MORE_THAN_CAME)
    op.execute(CHECKED_FOR_EACH_REFUND)


def downgrade() -> None:
    op.execute("DROP TRIGGER refund_never_more_than_came ON payment")
    op.execute("DROP FUNCTION refund_never_more_than_came()")
    op.drop_table("match_difference")
    op.drop_table("portal_line")
    op.drop_table("portal_statement")
    op.drop_table("daily_match")
    op.drop_table("payout_order")
    op.drop_table("payout_number")
    op.drop_table("refund_order")
    op.drop_table("received_money")
    op.drop_table("provider_sweep")
    op.drop_table("fee_bill_part")
    op.drop_table("fee_bill_line")
    op.drop_table("payment_query")
    op.drop_table("payment_event")
    op.drop_table("finance_case")
    op.drop_constraint("fk_fee_bill_paid_by_payment_id_payment", "fee_bill", type_="foreignkey")
    op.drop_table("payment")
    op.drop_table("fee_bill")
    op.drop_constraint(op.f("ck_parcel_asked"), "parcel", type_="check")
    op.drop_column("parcel", "asked")
