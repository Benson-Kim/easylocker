"""Settings, locations, capacity and rate cards

Revision ID: 0005
Revises: 0003
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

from app.shared.table_access import allow_insert_update, make_append_only

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None

MOMENT = sa.DateTime(timezone=True)


def upgrade() -> None:
    op.create_table(
        "location",
        sa.Column("kind", sa.Text(), nullable=False),
        sa.Column("code", sa.Text(), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("address", sa.Text(), nullable=False),
        sa.Column("landmark", sa.Text(), nullable=True),
        sa.Column("area", sa.Text(), nullable=False),
        sa.Column("area_key", sa.Text(), nullable=False),
        sa.Column("latitude", sa.Float(), nullable=False),
        sa.Column("longitude", sa.Float(), nullable=False),
        sa.Column("plus_code", sa.Text(), nullable=True),
        sa.Column("timezone", sa.Text(), nullable=False),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column("capabilities", postgresql.JSONB(), nullable=False),
        sa.Column("max_length_mm", sa.Integer(), nullable=False),
        sa.Column("max_width_mm", sa.Integer(), nullable=False),
        sa.Column("max_height_mm", sa.Integer(), nullable=False),
        sa.Column("max_weight_g", sa.Integer(), nullable=False),
        sa.Column("contract_id", sa.Uuid(), nullable=True),
        sa.Column("placement_start", sa.Date(), nullable=True),
        sa.Column("placement_end", sa.Date(), nullable=True),
        sa.Column("last_contact_at", MOMENT, nullable=True),
        sa.Column("schedule_version", sa.Integer(), nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("organisation_id", sa.Uuid(), nullable=False),
        sa.Column("updated_at", MOMENT, nullable=False),
        sa.Column("created_at", MOMENT, nullable=False),
        sa.CheckConstraint(
            "kind IN ('point', 'desk', 'hub', 'locker')", name=op.f("ck_location_kind")
        ),
        sa.CheckConstraint(
            "status IN ('planned', 'active', 'offline', 'fault', 'draining', 'inactive', 'suspended')",
            name=op.f("ck_location_status"),
        ),
        sa.CheckConstraint(
            "latitude BETWEEN -90 AND 90 AND longitude BETWEEN -180 AND 180",
            name=op.f("ck_location_position"),
        ),
        sa.CheckConstraint(
            "max_length_mm >= max_width_mm AND max_width_mm >= max_height_mm AND max_height_mm >= 1 AND max_weight_g >= 1",
            name=op.f("ck_location_max_parcel"),
        ),
        sa.CheckConstraint("placement_end > placement_start", name=op.f("ck_location_placement")),
        sa.ForeignKeyConstraint(["organisation_id"], ["organisation.id"], name="fk_location_organisation_id_organisation"),
        sa.PrimaryKeyConstraint("id", name="pk_location"),
        sa.UniqueConstraint("organisation_id", "code", name="uq_location_organisation_id_code"),
    )
    op.create_index("ix_location_kind_status_area_key", "location", ["kind", "status", "area_key"])
    op.create_index("ix_location_latitude_longitude", "location", ["latitude", "longitude"])
    op.create_index(
        "ix_location_organisation_id_created_at_id",
        "location",
        ["organisation_id", "created_at", "id"],
    )
    op.create_table(
        "rate_card",
        sa.Column("kind", sa.Text(), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("currency", sa.CHAR(length=3), nullable=False),
        sa.Column("rules_version", sa.Integer(), nullable=False),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column("effective_from", MOMENT, nullable=True),
        sa.Column("effective_to", MOMENT, nullable=True),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("organisation_id", sa.Uuid(), nullable=False),
        sa.Column("updated_at", MOMENT, nullable=False),
        sa.Column("created_at", MOMENT, nullable=False),
        sa.CheckConstraint("kind IN ('party', 'platform')", name=op.f("ck_rate_card_kind")),
        sa.CheckConstraint(
            "status <> 'published' OR effective_from IS NOT NULL",
            name=op.f("ck_rate_card_published"),
        ),
        sa.CheckConstraint(
            "status IN ('draft', 'published', 'retired')", name=op.f("ck_rate_card_status")
        ),
        sa.CheckConstraint("effective_to >= effective_from", name=op.f("ck_rate_card_dates")),
        sa.ForeignKeyConstraint(["organisation_id"], ["organisation.id"], name="fk_rate_card_organisation_id_organisation"),
        sa.PrimaryKeyConstraint("id", name="pk_rate_card"),
        sa.UniqueConstraint("id", "organisation_id", name="uq_rate_card_id_organisation_id"),
    )
    op.create_index(
        "ix_rate_card_organisation_id_created_at_id",
        "rate_card",
        ["organisation_id", "created_at", "id"],
    )
    op.create_index(
        "ix_rate_card_status_created_at_id", "rate_card", ["status", "created_at", "id"]
    )
    op.create_index(
        "uq_rate_card_organisation_id_kind",
        "rate_card",
        ["organisation_id", "kind"],
        unique=True,
        postgresql_where=sa.text("status = 'published' AND effective_to IS NULL"),
    )
    op.create_table(
        "setting",
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("scope_kind", sa.Text(), nullable=True),
        sa.Column("scope_id", sa.Uuid(), nullable=True),
        sa.Column("value", postgresql.JSONB(), nullable=False),
        sa.Column("effective_from", MOMENT, nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("changed_by", sa.Uuid(), nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("created_at", MOMENT, nullable=False),
        sa.CheckConstraint(
            "scope_kind IN ('organisation', 'location')", name=op.f("ck_setting_scope_kind")
        ),
        sa.CheckConstraint(
            "(scope_kind IS NULL) = (scope_id IS NULL)", name=op.f("ck_setting_scope_is_complete")
        ),
        sa.CheckConstraint("revision >= 1", name=op.f("ck_setting_revision")),
        sa.ForeignKeyConstraint(["changed_by"], ["user.id"], name="fk_setting_changed_by_user"),
        sa.PrimaryKeyConstraint("id", name="pk_setting"),
        sa.UniqueConstraint(
            "name",
            "scope_kind",
            "scope_id",
            "revision",
            name="uq_setting_name_scope_kind_scope_id_revision",
            postgresql_nulls_not_distinct=True,
        ),
    )
    op.create_table(
        "capacity_hold",
        sa.Column("parcel_id", sa.Uuid(), nullable=False),
        sa.Column("location_id", sa.Uuid(), nullable=False),
        sa.Column("compartment_id", sa.Uuid(), nullable=True),
        sa.Column("kind", sa.Text(), nullable=False),
        sa.Column("size_class", sa.Text(), nullable=False),
        sa.Column("expires_at", MOMENT, nullable=True),
        sa.Column("released_at", MOMENT, nullable=True),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("updated_at", MOMENT, nullable=False),
        sa.Column("created_at", MOMENT, nullable=False),
        sa.CheckConstraint(
            "(kind = 'reserved') = (expires_at IS NOT NULL)",
            name=op.f("ck_capacity_hold_only_reservations_expire"),
        ),
        sa.CheckConstraint(
            "kind IN ('reserved', 'occupied', 'evidence')", name=op.f("ck_capacity_hold_kind")
        ),
        sa.ForeignKeyConstraint(
            ["location_id"], ["location.id"], name="fk_capacity_hold_location_id_location"
        ),
        sa.PrimaryKeyConstraint("id", name="pk_capacity_hold"),
    )
    op.create_index(
        "ix_capacity_hold_expires_at",
        "capacity_hold",
        ["expires_at"],
        postgresql_where=sa.text("released_at IS NULL"),
    )
    op.create_index(
        "ix_capacity_hold_location_id_created_at_id",
        "capacity_hold",
        ["location_id", "created_at", "id"],
        postgresql_where=sa.text("released_at IS NULL"),
    )
    op.create_index(
        "uq_capacity_hold_compartment_id",
        "capacity_hold",
        ["compartment_id"],
        unique=True,
        postgresql_where=sa.text("released_at IS NULL"),
    )
    op.create_index(
        "uq_capacity_hold_parcel_id",
        "capacity_hold",
        ["parcel_id"],
        unique=True,
        postgresql_where=sa.text("released_at IS NULL"),
    )
    op.create_table(
        "opening_exception",
        sa.Column("location_id", sa.Uuid(), nullable=False),
        sa.Column("schedule_version", sa.Integer(), nullable=False),
        sa.Column("on_date", sa.Date(), nullable=False),
        sa.Column("closed", sa.Boolean(), nullable=False),
        sa.Column("opens", sa.Time(), nullable=True),
        sa.Column("closes", sa.Time(), nullable=True),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("created_at", MOMENT, nullable=False),
        sa.CheckConstraint(
            "closes > opens OR closes = '00:00'", name=op.f("ck_opening_exception_hours")
        ),
        sa.CheckConstraint(
            "closed = (opens IS NULL) AND closed = (closes IS NULL)",
            name=op.f("ck_opening_exception_closed_or_hours"),
        ),
        sa.ForeignKeyConstraint(
            ["location_id"], ["location.id"], name="fk_opening_exception_location_id_location"
        ),
        sa.PrimaryKeyConstraint("id", name="pk_opening_exception"),
        sa.UniqueConstraint(
            "location_id",
            "schedule_version",
            "on_date",
            name="uq_opening_exception_location_id_schedule_version_on_date",
        ),
    )
    op.create_table(
        "opening_hours",
        sa.Column("location_id", sa.Uuid(), nullable=False),
        sa.Column("schedule_version", sa.Integer(), nullable=False),
        sa.Column("weekday", sa.Integer(), nullable=False),
        sa.Column("opens", sa.Time(), nullable=False),
        sa.Column("closes", sa.Time(), nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("created_at", MOMENT, nullable=False),
        sa.CheckConstraint(
            "closes > opens OR closes = '00:00'", name=op.f("ck_opening_hours_hours")
        ),
        sa.CheckConstraint("weekday BETWEEN 0 AND 6", name=op.f("ck_opening_hours_weekday")),
        sa.ForeignKeyConstraint(
            ["location_id"], ["location.id"], name="fk_opening_hours_location_id_location"
        ),
        sa.PrimaryKeyConstraint("id", name="pk_opening_hours"),
        sa.UniqueConstraint(
            "location_id",
            "schedule_version",
            "weekday",
            "opens",
            name="uq_opening_hours_location_id_schedule_version_weekday_opens",
        ),
    )
    op.create_table(
        "point_terms",
        sa.Column("location_id", sa.Uuid(), nullable=False),
        sa.Column("commission_per_parcel", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("currency", sa.CHAR(length=3), nullable=False),
        sa.Column("max_parcels", sa.Integer(), nullable=False),
        sa.Column("max_hold_days", sa.Integer(), nullable=False),
        sa.Column("effective_from", sa.Date(), nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("updated_at", MOMENT, nullable=False),
        sa.Column("created_at", MOMENT, nullable=False),
        sa.CheckConstraint("commission_per_parcel >= 0", name=op.f("ck_point_terms_commission")),
        sa.CheckConstraint("max_hold_days >= 1", name=op.f("ck_point_terms_max_hold_days")),
        sa.CheckConstraint("max_parcels >= 1", name=op.f("ck_point_terms_max_parcels")),
        sa.ForeignKeyConstraint(
            ["location_id"], ["location.id"], name="fk_point_terms_location_id_location"
        ),
        sa.PrimaryKeyConstraint("id", name="pk_point_terms"),
        sa.UniqueConstraint("location_id", name="uq_point_terms_location_id"),
    )
    op.create_table(
        "rate_rule",
        sa.Column("rate_card_id", sa.Uuid(), nullable=False),
        sa.Column("rules_version", sa.Integer(), nullable=False),
        sa.Column("leg_kind", sa.Text(), nullable=False),
        sa.Column("service", sa.Text(), nullable=False),
        sa.Column("zone_from", sa.Text(), nullable=True),
        sa.Column("zone_from_key", sa.Text(), nullable=True),
        sa.Column("zone_to", sa.Text(), nullable=True),
        sa.Column("zone_to_key", sa.Text(), nullable=True),
        sa.Column("weight_from_g", sa.Integer(), nullable=False),
        sa.Column("weight_to_g", sa.Integer(), nullable=False),
        sa.Column("price", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("payee_organisation_id", sa.Uuid(), nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("created_at", MOMENT, nullable=False),
        sa.CheckConstraint(
            "leg_kind IN ('collect', 'line_haul', 'door', 'locker_handling', 'return', 'platform_fee')",
            name=op.f("ck_rate_rule_leg_kind"),
        ),
        sa.CheckConstraint(
            "service IN ('same_day', 'next_day', 'standard')", name=op.f("ck_rate_rule_service")
        ),
        sa.CheckConstraint("price >= 0", name=op.f("ck_rate_rule_price")),
        sa.CheckConstraint(
            "weight_from_g >= 0 AND weight_to_g > weight_from_g",
            name=op.f("ck_rate_rule_weight_band"),
        ),
        sa.ForeignKeyConstraint(
            ["rate_card_id", "payee_organisation_id"],
            ["rate_card.id", "rate_card.organisation_id"],
            name="fk_rate_rule_rate_card_id_payee_organisation_id_rate_card",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_rate_rule"),
    )
    op.create_index(
        "ix_rate_rule_rate_card_id_rules_version", "rate_rule", ["rate_card_id", "rules_version"]
    )

    for table in ("location", "point_terms", "capacity_hold", "rate_card"):
        allow_insert_update(table)
    for table in ("setting", "opening_hours", "opening_exception", "rate_rule"):
        make_append_only(table)


def downgrade() -> None:
    op.drop_table("rate_rule")
    op.drop_table("point_terms")
    op.drop_table("opening_hours")
    op.drop_table("opening_exception")
    op.drop_table("capacity_hold")
    op.drop_table("setting")
    op.drop_table("rate_card")
    op.drop_table("location")
