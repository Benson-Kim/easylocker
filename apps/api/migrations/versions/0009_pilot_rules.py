"""Interim activation requests, collection addresses, and how a parcel was accepted

Revision ID: 0009
Revises: 0006
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

from app.shared.table_access import allow_insert_update

revision = "0009"
down_revision = "0006"
branch_labels = None
depends_on = None

MOMENT = sa.DateTime(timezone=True)


def upgrade() -> None:
    op.create_table(
        "location_activation_request",
        sa.Column("organisation_id", sa.Uuid(), nullable=False),
        sa.Column("location_id", sa.Uuid(), nullable=False),
        sa.Column("location_version", sa.Integer(), nullable=False),
        sa.Column("waived", JSONB(), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("requested_by", sa.Uuid(), nullable=False),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column("decided_by", sa.Uuid(), nullable=True),
        sa.Column("decided_at", MOMENT, nullable=True),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("updated_at", MOMENT, nullable=False),
        sa.Column("created_at", MOMENT, nullable=False),
        sa.CheckConstraint(
            "status IN ('open', 'approved', 'declined', 'lapsed')",
            name=op.f("ck_location_activation_request_status"),
        ),
        sa.CheckConstraint("reason <> ''", name=op.f("ck_location_activation_request_reason")),
        sa.CheckConstraint(
            "jsonb_array_length(waived) > 0", name=op.f("ck_location_activation_request_waived")
        ),
        sa.CheckConstraint(
            "(status IN ('approved', 'declined')) = (decided_by IS NOT NULL)"
            " AND (decided_by IS NULL) = (decided_at IS NULL)",
            name=op.f("ck_location_activation_request_decided"),
        ),
        sa.CheckConstraint(
            "status <> 'approved' OR decided_by <> requested_by",
            name=op.f("ck_location_activation_request_two_people"),
        ),
        sa.ForeignKeyConstraint(
            ["organisation_id"],
            ["organisation.id"],
            name="fk_location_activation_request_organisation_id_organisation",
        ),
        sa.ForeignKeyConstraint(
            ["location_id"],
            ["location.id"],
            name="fk_location_activation_request_location_id_location",
        ),
        sa.ForeignKeyConstraint(
            ["requested_by"],
            ["user.id"],
            name="fk_location_activation_request_requested_by_user",
        ),
        sa.ForeignKeyConstraint(
            ["decided_by"], ["user.id"], name="fk_location_activation_request_decided_by_user"
        ),
        sa.PrimaryKeyConstraint("id", name="pk_location_activation_request"),
    )
    op.create_index(
        "uq_location_activation_request_open",
        "location_activation_request",
        ["location_id"],
        unique=True,
        postgresql_where=sa.text("status = 'open'"),
    )
    op.create_index(
        "ix_location_activation_request_status_created_at_id",
        "location_activation_request",
        ["status", "created_at", "id"],
    )
    allow_insert_update("location_activation_request")

    op.create_table(
        "seller_collection_address",
        sa.Column("address_id", sa.Uuid(), nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("organisation_id", sa.Uuid(), nullable=False),
        sa.Column("updated_at", MOMENT, nullable=False),
        sa.Column("created_at", MOMENT, nullable=False),
        sa.ForeignKeyConstraint(
            ["organisation_id", "address_id"],
            ["address.organisation_id", "address.id"],
            name="fk_seller_collection_address_organisation_id_address_id_address",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_seller_collection_address"),
        sa.UniqueConstraint(
            "organisation_id", name="uq_seller_collection_address_organisation_id"
        ),
    )
    allow_insert_update("seller_collection_address")

    op.add_column("setting", sa.Column("reason", sa.Text(), nullable=True))
    op.create_check_constraint(op.f("ck_setting_reason"), "setting", "reason <> ''")

    op.add_column("parcel", sa.Column("refused_goods_version", sa.Integer(), nullable=True))
    op.add_column("parcel", sa.Column("pickup_area", sa.Text(), nullable=True))
    op.add_column("parcel", sa.Column("drop_off_location_id", sa.Uuid(), nullable=True))
    op.add_column(
        "parcel",
        sa.Column(
            "contents_check_required",
            sa.Boolean(),
            server_default=sa.text("false"),
            nullable=False,
        ),
    )
    op.create_check_constraint(
        op.f("ck_parcel_contents_seen"),
        "parcel",
        "NOT contents_check_required OR destination_kind = 'POINT'"
        " OR drop_off_location_id IS NOT NULL OR status NOT IN ('BOOKED', 'READY')",
    )


def downgrade() -> None:
    op.drop_constraint(op.f("ck_parcel_contents_seen"), "parcel", type_="check")
    op.drop_column("parcel", "contents_check_required")
    op.drop_column("parcel", "drop_off_location_id")
    op.drop_column("parcel", "pickup_area")
    op.drop_column("parcel", "refused_goods_version")
    op.drop_constraint(op.f("ck_setting_reason"), "setting", type_="check")
    op.drop_column("setting", "reason")
    op.drop_table("seller_collection_address")
    op.drop_table("location_activation_request")
