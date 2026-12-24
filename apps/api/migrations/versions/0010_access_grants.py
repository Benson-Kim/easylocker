"""Access grants, what each device was sent, and wrong codes

Revision ID: 0010
Revises: 0006
"""

import sqlalchemy as sa
from alembic import op

from app.shared.table_access import allow_insert_update, make_append_only

revision = "0010"
down_revision = "0009"
branch_labels = None
depends_on = None

MOMENT = sa.DateTime(timezone=True)


def upgrade() -> None:
    op.create_table(
        "access_grant",
        sa.Column("parcel_id", sa.Uuid(), nullable=False),
        sa.Column("leg_id", sa.Uuid(), nullable=True),
        sa.Column("purpose", sa.Text(), nullable=False),
        sa.Column("delivery_mode", sa.Text(), nullable=False),
        sa.Column("bound_rider_id", sa.Uuid(), nullable=True),
        sa.Column("holder_kind", sa.Text(), nullable=False),
        sa.Column("holder_id", sa.Uuid(), nullable=False),
        sa.Column("code_ciphertext", sa.LargeBinary(), nullable=True),
        sa.Column("verifier", sa.LargeBinary(), nullable=False),
        sa.Column("server_key_id", sa.Text(), nullable=False),
        sa.Column("attempt_limit", sa.Integer(), nullable=False),
        sa.Column("generation", sa.Integer(), nullable=False),
        sa.Column("replaced_by", sa.Uuid(), nullable=True),
        sa.Column("not_before", MOMENT, nullable=False),
        sa.Column("expires_at", MOMENT, nullable=False),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False),
        sa.Column("consumed_at", MOMENT, nullable=True),
        sa.Column("consumed_handover_id", sa.Uuid(), nullable=True),
        sa.Column("custody_event_due", sa.Boolean(), nullable=False),
        sa.Column("locked_at", MOMENT, nullable=True),
        sa.Column("revoked_at", MOMENT, nullable=True),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("updated_at", MOMENT, nullable=False),
        sa.Column("created_at", MOMENT, nullable=False),
        sa.CheckConstraint(
            "(code_ciphertext IS NOT NULL) = (status IN ('issued', 'pushed', 'armed'))",
            name=op.f("ck_access_grant_code_kept_only_while_live"),
        ),
        sa.CheckConstraint(
            "(status <> 'locked' OR locked_at IS NOT NULL) AND (status <> 'revoked' OR revoked_at IS NOT NULL) AND (replaced_by IS NULL OR revoked_at IS NOT NULL)",
            name=op.f("ck_access_grant_closed"),
        ),
        sa.CheckConstraint(
            "(status = 'consumed') = (consumed_at IS NOT NULL) AND (consumed_at IS NULL) = (consumed_handover_id IS NULL) AND (NOT custody_event_due OR status = 'consumed')",
            name=op.f("ck_access_grant_consumed"),
        ),
        sa.CheckConstraint(
            "CASE purpose WHEN 'collect' THEN holder_kind = 'seller' WHEN 'return' THEN holder_kind = 'seller' WHEN 'handover' THEN holder_kind = 'recipient' AND holder_id = parcel_id WHEN 'deposit' THEN holder_kind = 'rider' AND holder_id IS NOT DISTINCT FROM bound_rider_id WHEN 'transfer' THEN holder_kind IN ('rider', 'location') ELSE holder_kind = 'technician' END",
            name=op.f("ck_access_grant_code_holder"),
        ),
        sa.CheckConstraint(
            "delivery_mode IN ('online', 'offline')", name=op.f("ck_access_grant_delivery_mode")
        ),
        sa.CheckConstraint(
            "holder_kind IN ('seller', 'recipient', 'rider', 'location', 'technician')",
            name=op.f("ck_access_grant_holder_kind"),
        ),
        sa.CheckConstraint(
            "leg_id IS NOT NULL OR purpose IN ('handover', 'service')",
            name=op.f("ck_access_grant_needs_leg"),
        ),
        sa.CheckConstraint(
            "purpose IN ('collect', 'transfer', 'deposit', 'handover', 'return', 'service')",
            name=op.f("ck_access_grant_purpose"),
        ),
        sa.CheckConstraint(
            "status IN ('issued', 'pushed', 'armed', 'consumed', 'revoked', 'locked', 'expired')",
            name=op.f("ck_access_grant_status"),
        ),
        sa.CheckConstraint("expires_at > not_before", name=op.f("ck_access_grant_window")),
        sa.CheckConstraint(
            "generation > 0 AND attempt_limit BETWEEN 1 AND 10 AND attempts BETWEEN 0 AND attempt_limit",
            name=op.f("ck_access_grant_counts"),
        ),
        sa.CheckConstraint("octet_length(verifier) = 32", name=op.f("ck_access_grant_verifier")),
        sa.ForeignKeyConstraint(
            ["leg_id"], ["parcel_leg.id"], name=op.f("fk_access_grant_leg_id_parcel_leg")
        ),
        sa.ForeignKeyConstraint(
            ["parcel_id"], ["parcel.id"], name=op.f("fk_access_grant_parcel_id_parcel")
        ),
        sa.ForeignKeyConstraint(
            ["replaced_by"],
            ["access_grant.id"],
            name=op.f("fk_access_grant_replaced_by_access_grant"),
            initially="DEFERRED",
            deferrable=True,
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_access_grant")),
    )
    op.create_index(
        op.f("ix_access_grant_expires_at"),
        "access_grant",
        ["expires_at"],
        unique=False,
        postgresql_where=sa.text("status IN ('issued', 'pushed', 'armed')"),
    )
    op.create_index(
        op.f("ix_access_grant_parcel_id_created_at_id"),
        "access_grant",
        ["parcel_id", "created_at", "id"],
        unique=False,
    )
    op.create_index(
        "uq_access_grant_live",
        "access_grant",
        ["parcel_id", "leg_id", "purpose"],
        unique=True,
        postgresql_where=sa.text("status IN ('issued', 'pushed', 'armed')"),
        postgresql_nulls_not_distinct=True,
    )
    op.create_table(
        "grant_batch",
        sa.Column("device_id", sa.Uuid(), nullable=False),
        sa.Column("sequence", sa.BigInteger(), nullable=False),
        sa.Column("key_id", sa.Text(), nullable=False),
        sa.Column("signature", sa.LargeBinary(), nullable=False),
        sa.Column("sent_at", MOMENT, nullable=False),
        sa.Column("acknowledged_at", MOMENT, nullable=True),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.CheckConstraint("octet_length(signature) = 64", name=op.f("ck_grant_batch_signature")),
        sa.CheckConstraint("sequence > 0", name=op.f("ck_grant_batch_sequence")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_grant_batch")),
        sa.UniqueConstraint(
            "device_id", "sequence", name=op.f("uq_grant_batch_device_id_sequence")
        ),
        sa.UniqueConstraint("id", "device_id", name=op.f("uq_grant_batch_id_device_id")),
    )
    op.create_index(
        op.f("ix_grant_batch_device_id_sequence"),
        "grant_batch",
        ["device_id", "sequence"],
        unique=False,
        postgresql_where=sa.text("acknowledged_at IS NULL"),
    )
    op.create_table(
        "grant_batch_item",
        sa.Column("grant_batch_id", sa.Uuid(), nullable=False),
        sa.Column("device_id", sa.Uuid(), nullable=False),
        sa.Column("access_grant_id", sa.Uuid(), nullable=False),
        sa.Column("action", sa.Text(), nullable=False),
        sa.Column("verifier", sa.LargeBinary(), nullable=True),
        sa.Column("handover_id", sa.Uuid(), nullable=True),
        sa.Column("from_kind", sa.Text(), nullable=True),
        sa.Column("from_id", sa.Uuid(), nullable=True),
        sa.Column("to_kind", sa.Text(), nullable=True),
        sa.Column("to_id", sa.Uuid(), nullable=True),
        sa.Column("compartment_id", sa.Uuid(), nullable=True),
        sa.Column("acknowledged_at", MOMENT, nullable=True),
        sa.Column("last_rejection_sequence", sa.BigInteger(), nullable=True),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.CheckConstraint("action IN ('arm', 'revoke')", name=op.f("ck_grant_batch_item_action")),
        sa.CheckConstraint(
            "from_kind IN ('SELLER', 'RIDER', 'LOCATION', 'COMPARTMENT', 'RECIPIENT', 'OPERATOR')",
            name=op.f("ck_grant_batch_item_from_kind"),
        ),
        sa.CheckConstraint(
            "num_nonnulls(verifier, handover_id, from_kind, from_id, to_kind, to_id) = CASE action WHEN 'arm' THEN 6 ELSE 0 END",
            name=op.f("ck_grant_batch_item_content"),
        ),
        sa.CheckConstraint(
            "to_kind IN ('SELLER', 'RIDER', 'LOCATION', 'COMPARTMENT', 'RECIPIENT', 'OPERATOR')",
            name=op.f("ck_grant_batch_item_to_kind"),
        ),
        sa.CheckConstraint(
            "octet_length(verifier) = 32", name=op.f("ck_grant_batch_item_verifier")
        ),
        sa.ForeignKeyConstraint(
            ["access_grant_id"],
            ["access_grant.id"],
            name=op.f("fk_grant_batch_item_access_grant_id_access_grant"),
        ),
        sa.ForeignKeyConstraint(
            ["grant_batch_id", "device_id"],
            ["grant_batch.id", "grant_batch.device_id"],
            name=op.f("fk_grant_batch_item_grant_batch_id_device_id_grant_batch"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_grant_batch_item")),
        sa.UniqueConstraint(
            "access_grant_id",
            "device_id",
            "action",
            name=op.f("uq_grant_batch_item_access_grant_id_device_id_action"),
        ),
    )
    op.create_index(
        op.f("ix_grant_batch_item_device_id_access_grant_id"),
        "grant_batch_item",
        ["device_id", "access_grant_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_grant_batch_item_grant_batch_id"),
        "grant_batch_item",
        ["grant_batch_id"],
        unique=False,
    )
    op.create_table(
        "grant_rejection",
        sa.Column("access_grant_id", sa.Uuid(), nullable=False),
        sa.Column("parcel_id", sa.Uuid(), nullable=False),
        sa.Column("location_id", sa.Uuid(), nullable=True),
        sa.Column("source_id", sa.Uuid(), nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("created_at", MOMENT, nullable=False),
        sa.ForeignKeyConstraint(
            ["access_grant_id"],
            ["access_grant.id"],
            name=op.f("fk_grant_rejection_access_grant_id_access_grant"),
        ),
        sa.ForeignKeyConstraint(
            ["parcel_id"], ["parcel.id"], name=op.f("fk_grant_rejection_parcel_id_parcel")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_grant_rejection")),
    )
    op.create_index(
        op.f("ix_grant_rejection_location_id_created_at"),
        "grant_rejection",
        ["location_id", "created_at"],
        unique=False,
    )
    op.create_index(
        op.f("ix_grant_rejection_parcel_id_created_at"),
        "grant_rejection",
        ["parcel_id", "created_at"],
        unique=False,
    )
    op.create_index(
        op.f("ix_grant_rejection_source_id_created_at"),
        "grant_rejection",
        ["source_id", "created_at"],
        unique=False,
    )
    # ### end Alembic commands ###
    allow_insert_update("access_grant")
    allow_insert_update("grant_batch")
    allow_insert_update("grant_batch_item")
    make_append_only("grant_rejection")


def downgrade() -> None:
    op.drop_table("grant_rejection")
    op.drop_table("grant_batch_item")
    op.drop_table("grant_batch")
    op.drop_table("access_grant")
