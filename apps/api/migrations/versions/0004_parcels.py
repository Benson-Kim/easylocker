"""Parcels, their legs and history, addresses and saved recipients

Revision ID: 0004
Revises: 0003
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

from app.shared.table_access import allow_insert_update, make_append_only

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None

MOMENT = sa.DateTime(timezone=True)
AMOUNT = sa.Numeric(12, 2)


def upgrade() -> None:
    op.create_table('address',
    sa.Column('free_text', sa.Text(), nullable=False),
    sa.Column('landmark', sa.Text(), nullable=True),
    sa.Column('pin_latitude', sa.Float(), nullable=True),
    sa.Column('pin_longitude', sa.Float(), nullable=True),
    sa.Column('pin_confirmed_by', sa.Text(), nullable=True),
    sa.Column('plus_code', sa.Text(), nullable=True),
    sa.Column('area', sa.Text(), nullable=True),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('updated_at', MOMENT, nullable=False),
    sa.Column('created_at', MOMENT, nullable=False),
    sa.CheckConstraint("pin_confirmed_by IN ('recipient', 'seller')", name=op.f('ck_address_pin_confirmed_by')),
    sa.CheckConstraint('(pin_latitude IS NULL) = (pin_longitude IS NULL) AND pin_latitude BETWEEN -90 AND 90 AND pin_longitude BETWEEN -180 AND 180', name=op.f('ck_address_pin')),
    sa.ForeignKeyConstraint(['organisation_id'], ['organisation.id'], name=op.f('fk_address_organisation_id_organisation')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_address')),
    sa.UniqueConstraint('organisation_id', 'id', name=op.f('uq_address_organisation_id_id')),
    )
    op.create_table('parcel',
    sa.Column('seller_organisation_id', sa.Uuid(), nullable=False),
    sa.Column('tracking_number', sa.Text(), nullable=False),
    sa.Column('booked_via', sa.Text(), nullable=False),
    sa.Column('recipient_name', sa.Text(), nullable=False),
    sa.Column('recipient_phone', sa.Text(), nullable=False),
    sa.Column('recipient_email', sa.Text(), nullable=True),
    sa.Column('length_mm', sa.Integer(), nullable=False),
    sa.Column('width_mm', sa.Integer(), nullable=False),
    sa.Column('height_mm', sa.Integer(), nullable=False),
    sa.Column('weight_g', sa.Integer(), nullable=False),
    sa.Column('contents', sa.Text(), nullable=False),
    sa.Column('declared_value', AMOUNT, nullable=True),
    sa.Column('prohibited_ack_at', MOMENT, nullable=False),
    sa.Column('service', sa.Text(), nullable=False),
    sa.Column('destination_kind', sa.Text(), nullable=False),
    sa.Column('destination_location_id', sa.Uuid(), nullable=True),
    sa.Column('destination_address_id', sa.Uuid(), nullable=True),
    sa.Column('quote_id', sa.Uuid(), nullable=False),
    sa.Column('price_total', AMOUNT, nullable=False),
    sa.Column('platform_fee', AMOUNT, nullable=False),
    sa.Column('currency', sa.CHAR(length=3), nullable=False),
    sa.Column('price_breakdown', postgresql.JSONB(), nullable=False),
    sa.Column('cod_expected', AMOUNT, nullable=False),
    sa.Column('status', sa.Text(), nullable=False),
    sa.Column('holder_kind', sa.Text(), nullable=False),
    sa.Column('holder_id', sa.Uuid(), nullable=False),
    sa.Column('unconfirmed_handoffs', postgresql.JSONB(), nullable=False),
    sa.Column('failed_attempts', sa.Integer(), nullable=False),
    sa.Column('door_refused_at', MOMENT, nullable=True),
    sa.Column('redirect_consent_at', MOMENT, nullable=True),
    sa.Column('cancel_reason', sa.Text(), nullable=True),
    sa.Column('cancel_note', sa.Text(), nullable=True),
    sa.Column('pickup_deadline', MOMENT, nullable=True),
    sa.Column('deadline_paused', sa.Interval(), nullable=False),
    sa.Column('deadline_extensions', sa.Integer(), nullable=False),
    sa.Column('delivered_at', MOMENT, nullable=True),
    sa.Column('delivered_by_device_id', sa.Uuid(), nullable=True),
    sa.Column('delivered_from_kind', sa.Text(), nullable=True),
    sa.Column('delivered_from_id', sa.Uuid(), nullable=True),
    sa.Column('delivered_from_status', sa.Text(), nullable=True),
    sa.Column('dispute_reason', sa.Text(), nullable=True),
    sa.Column('dispute_case_id', sa.Uuid(), nullable=True),
    sa.Column('dispute_opened_at', MOMENT, nullable=True),
    sa.Column('dispute_resume_status', sa.Text(), nullable=True),
    sa.Column('dispute_arrived_at', MOMENT, nullable=True),
    sa.Column('dispute_over_capacity', sa.Boolean(), nullable=True),
    sa.Column('in_custody_since', MOMENT, nullable=True),
    sa.Column('custody_approval', postgresql.JSONB(none_as_null=True), nullable=True),
    sa.Column('disposal_approval', postgresql.JSONB(none_as_null=True), nullable=True),
    sa.Column('returned_at', MOMENT, nullable=True),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('version', sa.Integer(), nullable=False),
    sa.Column('updated_at', MOMENT, nullable=False),
    sa.Column('created_at', MOMENT, nullable=False),
    sa.CheckConstraint("(holder_kind <> 'SELLER' OR holder_id = seller_organisation_id) AND (holder_kind <> 'RECIPIENT' OR holder_id = id)", name=op.f('ck_parcel_own_holder')),
    sa.CheckConstraint("(status = 'DELIVERED') = (holder_kind = 'RECIPIENT') AND (status = 'DELIVERED') = (delivered_at IS NOT NULL) AND num_nulls(delivered_at, delivered_by_device_id, delivered_from_kind, delivered_from_id, delivered_from_status) IN (0, 5)", name=op.f('ck_parcel_delivery')),
    sa.CheckConstraint("(status = 'DISPUTED') = (dispute_reason IS NOT NULL) AND num_nulls(dispute_reason, dispute_opened_at, dispute_resume_status) IN (0, 3)", name=op.f('ck_parcel_dispute')),
    sa.CheckConstraint("booked_via IN ('PORTAL', 'LINK', 'USSD', 'DESK', 'API')", name=op.f('ck_parcel_booked_via')),
    sa.CheckConstraint("cancel_reason IN ('CHANGED_MIND', 'BOOKED_BY_MISTAKE', 'NOT_PAID', 'SOLD_ELSEWHERE', 'OTHER')", name=op.f('ck_parcel_cancel_reason')),
    sa.CheckConstraint("cod_expected = 0 OR destination_kind <> 'LOCKER'", name=op.f('ck_parcel_no_cod_at_locker')),
    sa.CheckConstraint("destination_kind IN ('DOOR', 'POINT', 'LOCKER')", name=op.f('ck_parcel_destination_kind')),
    sa.CheckConstraint("dispute_reason IN ('WRONG', 'EMPTY', 'DAMAGED', 'PUT_BACK')", name=op.f('ck_parcel_dispute_reason')),
    sa.CheckConstraint("holder_kind IN ('SELLER', 'RIDER', 'LOCATION', 'COMPARTMENT', 'RECIPIENT', 'OPERATOR')", name=op.f('ck_parcel_holder_kind')),
    sa.CheckConstraint("jsonb_typeof(unconfirmed_handoffs) = 'array'", name=op.f('ck_parcel_unconfirmed')),
    sa.CheckConstraint("num_nonnulls(destination_location_id, destination_address_id) = 1 AND (destination_kind = 'DOOR') = (destination_address_id IS NOT NULL)", name=op.f('ck_parcel_destination')),
    sa.CheckConstraint("service IN ('SAME_DAY', 'NEXT_DAY', 'STANDARD')", name=op.f('ck_parcel_service')),
    sa.CheckConstraint("status <> 'IN_CUSTODY' OR in_custody_since IS NOT NULL", name=op.f('ck_parcel_custody_has_start')),
    sa.CheckConstraint("status IN ('BOOKED', 'READY', 'IN_TRANSIT', 'AT_HUB', 'OUT_FOR_DELIVERY', 'AT_POINT', 'IN_LOCKER', 'DISPUTED', 'EXPIRED', 'RETURNING', 'IN_CUSTODY', 'DELIVERED', 'RETURNED', 'CANCELLED', 'LOST', 'DAMAGED', 'DISPOSED')", name=op.f('ck_parcel_status')),
    sa.CheckConstraint("status NOT IN ('AT_POINT', 'IN_LOCKER') OR pickup_deadline IS NOT NULL", name=op.f('ck_parcel_waiting_has_deadline')),
    sa.CheckConstraint('cod_expected >= 0 AND declared_value >= 0 AND platform_fee >= 0 AND platform_fee <= price_total', name=op.f('ck_parcel_amounts')),
    sa.CheckConstraint('length_mm > 0 AND width_mm > 0 AND height_mm > 0 AND weight_g > 0', name=op.f('ck_parcel_size')),
    sa.ForeignKeyConstraint(['seller_organisation_id', 'destination_address_id'], ['address.organisation_id', 'address.id'], name=op.f('fk_parcel_seller_organisation_id_destination_address_id_address')),
    sa.ForeignKeyConstraint(['seller_organisation_id'], ['organisation.id'], name=op.f('fk_parcel_seller_organisation_id_organisation')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_parcel')),
    sa.UniqueConstraint('quote_id', name=op.f('uq_parcel_quote_id')),
    sa.UniqueConstraint('tracking_number', name=op.f('uq_parcel_tracking_number')),
    )
    op.create_index(op.f('ix_parcel_holder_kind_holder_id'), 'parcel', ['holder_kind', 'holder_id'], postgresql_where=sa.text("NOT (status IN ('CANCELLED', 'DAMAGED', 'DELIVERED', 'DISPOSED', 'LOST', 'RETURNED'))"))
    op.create_index('ix_parcel_needs_attention', 'parcel', ['seller_organisation_id', 'created_at', 'id'], postgresql_where=sa.text("status IN ('BOOKED', 'DISPUTED', 'RETURNING')"))
    op.create_index(op.f('ix_parcel_pickup_deadline'), 'parcel', ['pickup_deadline'], postgresql_where=sa.text("status IN ('AT_POINT', 'IN_LOCKER')"))
    op.create_index('ix_parcel_recipient_name_words', 'parcel', [sa.literal_column("to_tsvector('simple'::regconfig, recipient_name)")], postgresql_using='gin')
    op.create_index(op.f('ix_parcel_seller_organisation_id_created_at_id'), 'parcel', ['seller_organisation_id', 'created_at', 'id'])
    op.create_index(op.f('ix_parcel_seller_organisation_id_destination_kind_created_at_id'), 'parcel', ['seller_organisation_id', 'destination_kind', 'created_at', 'id'])
    op.create_index('ix_parcel_phone_suffix_seller_organisation_id', 'parcel', [sa.literal_column('"right"(recipient_phone, 4)'), 'seller_organisation_id'])
    op.create_index(op.f('ix_parcel_recipient_phone_seller_organisation_id'), 'parcel', ['recipient_phone', 'seller_organisation_id'])
    op.create_index(op.f('ix_parcel_created_at_id'), 'parcel', ['created_at', 'id'])
    op.create_index(op.f('ix_parcel_status_created_at_id'), 'parcel', ['status', 'created_at', 'id'])
    op.create_index(op.f('ix_parcel_seller_organisation_id_status_created_at_id'), 'parcel', ['seller_organisation_id', 'status', 'created_at', 'id'])
    op.create_table('saved_recipient',
    sa.Column('name', sa.Text(), nullable=False),
    sa.Column('phone', sa.Text(), nullable=False),
    sa.Column('email', sa.Text(), nullable=True),
    sa.Column('address_id', sa.Uuid(), nullable=True),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('version', sa.Integer(), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('updated_at', MOMENT, nullable=False),
    sa.Column('created_at', MOMENT, nullable=False),
    sa.ForeignKeyConstraint(['organisation_id', 'address_id'], ['address.organisation_id', 'address.id'], name=op.f('fk_saved_recipient_organisation_id_address_id_address')),
    sa.ForeignKeyConstraint(['organisation_id'], ['organisation.id'], name=op.f('fk_saved_recipient_organisation_id_organisation')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_saved_recipient')),
    sa.UniqueConstraint('organisation_id', 'phone', name=op.f('uq_saved_recipient_organisation_id_phone')),
    )
    op.create_index('ix_saved_recipient_name_words', 'saved_recipient', [sa.literal_column("to_tsvector('simple'::regconfig, name)")], postgresql_using='gin')
    op.create_index(op.f('ix_saved_recipient_organisation_id_created_at_id'), 'saved_recipient', ['organisation_id', 'created_at', 'id'])
    op.create_table('parcel_event',
    sa.Column('parcel_id', sa.Uuid(), nullable=False),
    sa.Column('parcel_version', sa.Integer(), nullable=False),
    sa.Column('ordinal', sa.Integer(), nullable=False),
    sa.Column('type', sa.Text(), nullable=False),
    sa.Column('schema_version', sa.Integer(), nullable=False),
    sa.Column('from_status', sa.Text(), nullable=True),
    sa.Column('to_status', sa.Text(), nullable=False),
    sa.Column('actor_kind', sa.Text(), nullable=False),
    sa.Column('actor_id', sa.Uuid(), nullable=True),
    sa.Column('cause_id', sa.Uuid(), nullable=True),
    sa.Column('occurred_at', MOMENT, nullable=False),
    sa.Column('data', postgresql.JSONB(), nullable=False),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('created_at', MOMENT, nullable=False),
    sa.CheckConstraint("actor_kind IN ('person', 'device', 'provider', 'system', 'anonymous')", name=op.f('ck_parcel_event_actor_kind')),
    sa.ForeignKeyConstraint(['parcel_id'], ['parcel.id'], name=op.f('fk_parcel_event_parcel_id_parcel')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_parcel_event')),
    sa.UniqueConstraint('parcel_id', 'parcel_version', 'ordinal', name=op.f('uq_parcel_event_parcel_id_parcel_version_ordinal')),
    )
    op.create_table('parcel_leg',
    sa.Column('parcel_id', sa.Uuid(), nullable=False),
    sa.Column('seq', sa.Integer(), nullable=False),
    sa.Column('stage', sa.Integer(), nullable=False),
    sa.Column('kind', sa.Text(), nullable=False),
    sa.Column('from_kind', sa.Text(), nullable=False),
    sa.Column('from_id', sa.Uuid(), nullable=False),
    sa.Column('to_kind', sa.Text(), nullable=False),
    sa.Column('to_id', sa.Uuid(), nullable=False),
    sa.Column('carrier_organisation_id', sa.Uuid(), nullable=True),
    sa.Column('rider_id', sa.Uuid(), nullable=True),
    sa.Column('status', sa.Text(), nullable=False),
    sa.Column('price', AMOUNT, nullable=False),
    sa.Column('payee_organisation_id', sa.Uuid(), nullable=True),
    sa.Column('started_at', MOMENT, nullable=True),
    sa.Column('closed_because', sa.Text(), nullable=True),
    sa.Column('failure_note', sa.Text(), nullable=False),
    sa.Column('assigned_by', sa.Uuid(), nullable=True),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('updated_at', MOMENT, nullable=False),
    sa.Column('created_at', MOMENT, nullable=False),
    sa.CheckConstraint("from_kind IN ('SELLER', 'LOCATION', 'ADDRESS')", name=op.f('ck_parcel_leg_from_kind')),
    sa.CheckConstraint("kind IN ('COLLECT', 'LINE_HAUL', 'FINAL', 'RETURN')", name=op.f('ck_parcel_leg_kind')),
    sa.CheckConstraint("status IN ('PLANNED', 'ASSIGNED', 'IN_PROGRESS', 'DONE', 'FAILED', 'SUPERSEDED')", name=op.f('ck_parcel_leg_status')),
    sa.CheckConstraint("to_kind IN ('SELLER', 'LOCATION', 'ADDRESS')", name=op.f('ck_parcel_leg_to_kind')),
    sa.CheckConstraint('price >= 0 AND seq > 0 AND stage > 0', name=op.f('ck_parcel_leg_numbers')),
    sa.ForeignKeyConstraint(['parcel_id'], ['parcel.id'], name=op.f('fk_parcel_leg_parcel_id_parcel')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_parcel_leg')),
    sa.UniqueConstraint('parcel_id', 'seq', name=op.f('uq_parcel_leg_parcel_id_seq')),
    )

    for table in ("address", "saved_recipient", "parcel", "parcel_leg"):
        allow_insert_update(table)
    make_append_only("parcel_event")


def downgrade() -> None:
    for table in ("parcel_event", "parcel_leg", "saved_recipient", "parcel", "address"):
        op.drop_table(table)
