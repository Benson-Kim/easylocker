"""Devices, their event logs and the chain of custody

Revision ID: 0007
Revises: 0006
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

from app.shared.table_access import allow_insert_update, make_append_only

revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None

MOMENT = sa.DateTime(timezone=True)


def upgrade() -> None:
    op.create_table(
        "device",
        sa.Column("organisation_id", sa.Uuid(), nullable=False),
        sa.Column("kind", sa.Text(), nullable=False),
        sa.Column("algorithm", sa.Text(), nullable=False),
        sa.Column("public_key", sa.LargeBinary(), nullable=False),
        sa.Column("key_fingerprint", sa.LargeBinary(), nullable=False),
        sa.Column("claimed_protection", sa.Text(), nullable=False),
        sa.Column("verified_protection", sa.Text(), nullable=True),
        sa.Column("sealed_verifier", sa.LargeBinary(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=True),
        sa.Column("location_id", sa.Uuid(), nullable=True),
        sa.Column("registered_by", sa.Uuid(), nullable=False),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column("app_version", sa.Text(), nullable=True),
        sa.Column("model", sa.Text(), nullable=True),
        sa.Column("release_ring", sa.Integer(), nullable=False),
        sa.Column("last_contact_at", MOMENT, nullable=True),
        sa.Column("battery_pct", sa.Integer(), nullable=True),
        sa.Column("last_sequence", sa.BigInteger(), nullable=False),
        sa.Column("acknowledged_through", sa.BigInteger(), nullable=False),
        sa.Column("judged_through", sa.BigInteger(), nullable=False),
        sa.Column("effective_at", MOMENT, nullable=True),
        sa.Column("revoked_at", MOMENT, nullable=True),
        sa.Column("revocation_reason", sa.Text(), nullable=True),
        sa.Column("revoked_at_sequence", sa.BigInteger(), nullable=True),
        sa.Column("revoked_by", sa.Uuid(), nullable=True),
        sa.Column("replaces_device_id", sa.Uuid(), nullable=True),
        sa.Column("replaced_last_sequence", sa.BigInteger(), nullable=True),
        sa.Column("approved_by", sa.Uuid(), nullable=True),
        sa.Column("approved_at", MOMENT, nullable=True),
        sa.Column("flagged_at", MOMENT, nullable=True),
        sa.Column("flag_reason", sa.Text(), nullable=True),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("updated_at", MOMENT, nullable=False),
        sa.Column("created_at", MOMENT, nullable=False),
        sa.CheckConstraint(
            "(status = 'revoked') = (revoked_at IS NOT NULL) AND num_nulls(revoked_at, revocation_reason, revoked_at_sequence) IN (0, 3)",
            name=op.f("ck_device_revocation"),
        ),
        sa.CheckConstraint("algorithm IN ('ed25519', 'p256')", name=op.f("ck_device_algorithm")),
        sa.CheckConstraint(
            "claimed_protection IN ('STRONGBOX', 'TEE', 'SECURE_HARDWARE', 'KEYSTORE_SOFTWARE', 'APP_MEMORY')",
            name=op.f("ck_device_claimed"),
        ),
        sa.CheckConstraint(
            "kind IN ('field_phone', 'desk', 'locker_controller', 'operations')",
            name=op.f("ck_device_kind"),
        ),
        sa.CheckConstraint(
            "octet_length(public_key) = CASE algorithm WHEN 'ed25519' THEN 32 ELSE 65 END",
            name=op.f("ck_device_key_length"),
        ),
        sa.CheckConstraint(
            "replaces_device_id IS NULL OR status IN ('registered', 'revoked') OR approved_by IS NOT NULL",
            name=op.f("ck_device_approved_replacement"),
        ),
        sa.CheckConstraint(
            "revocation_reason IN ('KEY_LOST', 'REPORTED_LOST', 'RETIRED', 'COMPROMISED', 'PAIRING_REJECTED')",
            name=op.f("ck_device_reason"),
        ),
        sa.CheckConstraint(
            "status IN ('registered', 'active', 'suspended', 'revoked')",
            name=op.f("ck_device_status"),
        ),
        sa.CheckConstraint(
            "verified_protection IN ('STRONGBOX', 'TEE', 'SECURE_HARDWARE', 'KEYSTORE_SOFTWARE', 'APP_MEMORY')",
            name=op.f("ck_device_verified"),
        ),
        sa.CheckConstraint(
            "0 <= judged_through AND judged_through <= acknowledged_through AND last_sequence >= 0 AND revoked_at_sequence <= last_sequence",
            name=op.f("ck_device_log"),
        ),
        sa.CheckConstraint(
            "approved_by <> registered_by AND approved_by <> user_id",
            name=op.f("ck_device_second_person"),
        ),
        sa.CheckConstraint("battery_pct BETWEEN 0 AND 100", name=op.f("ck_device_battery")),
        sa.CheckConstraint(
            "key_fingerprint = sha256(public_key)", name=op.f("ck_device_fingerprint")
        ),
        sa.CheckConstraint("num_nonnulls(user_id, location_id) = 1", name=op.f("ck_device_owner")),
        sa.ForeignKeyConstraint(
            ["approved_by"], ["user.id"], name=op.f("fk_device_approved_by_user")
        ),
        sa.ForeignKeyConstraint(
            ["location_id"], ["location.id"], name=op.f("fk_device_location_id_location")
        ),
        sa.ForeignKeyConstraint(
            ["organisation_id"],
            ["organisation.id"],
            name=op.f("fk_device_organisation_id_organisation"),
        ),
        sa.ForeignKeyConstraint(
            ["registered_by"], ["user.id"], name=op.f("fk_device_registered_by_user")
        ),
        sa.ForeignKeyConstraint(
            ["replaces_device_id"], ["device.id"], name=op.f("fk_device_replaces_device_id_device")
        ),
        sa.ForeignKeyConstraint(
            ["revoked_by"], ["user.id"], name=op.f("fk_device_revoked_by_user")
        ),
        sa.ForeignKeyConstraint(["user_id"], ["user.id"], name=op.f("fk_device_user_id_user")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_device")),
        sa.UniqueConstraint("key_fingerprint", name=op.f("uq_device_key_fingerprint")),
    )
    op.create_index("ix_device_created_at_id", "device", ["created_at", "id"])
    op.create_index("ix_device_last_contact_at", "device", ["last_contact_at"])
    op.create_index("ix_device_location_id", "device", ["location_id"])
    op.create_index(
        "ix_device_organisation_id_created_at_id", "device", ["organisation_id", "created_at", "id"]
    )
    op.create_index(
        "ix_device_unjudged",
        "device",
        ["id"],
        postgresql_where=sa.text("judged_through < acknowledged_through"),
    )
    op.create_index("ix_device_user_id", "device", ["user_id"])
    op.create_index(
        "ix_device_waiting_behind_gap",
        "device",
        ["id"],
        postgresql_where=sa.text("acknowledged_through < last_sequence"),
    )
    op.create_table(
        "device_event",
        sa.Column("device_id", sa.Uuid(), nullable=False),
        sa.Column("sequence", sa.BigInteger(), nullable=False),
        sa.Column("receipt_order", sa.BigInteger(), sa.Identity(always=True), nullable=False),
        sa.Column("kind", sa.Text(), nullable=True),
        sa.Column("payload", postgresql.JSONB(none_as_null=True), nullable=True),
        sa.Column("prev_hash", sa.LargeBinary(), nullable=True),
        sa.Column("signature", sa.LargeBinary(), nullable=True),
        sa.Column("occurred_at", MOMENT, nullable=True),
        sa.Column("raw", sa.LargeBinary(), nullable=False),
        sa.Column("event_hash", sa.LargeBinary(), nullable=False),
        sa.Column("status_at_receipt", sa.Text(), nullable=False),
        sa.Column("revoked_at_sequence", sa.BigInteger(), nullable=True),
        sa.Column("received_at", MOMENT, nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.CheckConstraint(
            "status_at_receipt IN ('REGISTERED', 'ACTIVE', 'SUSPENDED', 'REVOKED')",
            name=op.f("ck_device_event_status_at_receipt"),
        ),
        sa.CheckConstraint(
            "num_nonnulls(kind, prev_hash, signature) IN (0, 3)", name=op.f("ck_device_event_read")
        ),
        sa.CheckConstraint(
            "octet_length(event_hash) = 32", name=op.f("ck_device_event_event_hash")
        ),
        sa.CheckConstraint("sequence >= 1", name=op.f("ck_device_event_sequence")),
        sa.ForeignKeyConstraint(
            ["device_id"], ["device.id"], name=op.f("fk_device_event_device_id_device")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_device_event")),
        sa.UniqueConstraint(
            "device_id", "sequence", name=op.f("uq_device_event_device_id_sequence")
        ),
        sa.UniqueConstraint("receipt_order", name=op.f("uq_device_event_receipt_order")),
    )
    op.create_index(
        "ix_device_event_device_id_event_hash", "device_event", ["device_id", "event_hash"]
    )
    op.create_index("ix_device_event_received_at", "device_event", ["received_at"])
    op.create_table(
        "device_gap",
        sa.Column("device_id", sa.Uuid(), nullable=False),
        sa.Column("first_missing", sa.BigInteger(), nullable=False),
        sa.Column("last_missing", sa.BigInteger(), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("decided_by", sa.Uuid(), nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("created_at", MOMENT, nullable=False),
        sa.CheckConstraint(
            "1 <= first_missing AND first_missing <= last_missing",
            name=op.f("ck_device_gap_numbers"),
        ),
        sa.ForeignKeyConstraint(
            ["decided_by"], ["user.id"], name=op.f("fk_device_gap_decided_by_user")
        ),
        sa.ForeignKeyConstraint(
            ["device_id"], ["device.id"], name=op.f("fk_device_gap_device_id_device")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_device_gap")),
        sa.UniqueConstraint(
            "device_id", "first_missing", name=op.f("uq_device_gap_device_id_first_missing")
        ),
    )
    op.create_table(
        "stray_event",
        sa.Column("device_id", sa.Uuid(), nullable=False),
        sa.Column("sequence", sa.BigInteger(), nullable=True),
        sa.Column("raw", sa.LargeBinary(), nullable=False),
        sa.Column("raw_hash", sa.LargeBinary(), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("received_at", MOMENT, nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.ForeignKeyConstraint(
            ["device_id"], ["device.id"], name=op.f("fk_stray_event_device_id_device")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_stray_event")),
        sa.UniqueConstraint(
            "device_id", "raw_hash", name=op.f("uq_stray_event_device_id_raw_hash")
        ),
    )
    op.create_table(
        "access_log",
        sa.Column("location_id", sa.Uuid(), nullable=True),
        sa.Column("compartment_id", sa.Uuid(), nullable=True),
        sa.Column("parcel_id", sa.Uuid(), nullable=True),
        sa.Column("actor_kind", sa.Text(), nullable=False),
        sa.Column("actor_id", sa.Uuid(), nullable=True),
        sa.Column("action", sa.Text(), nullable=False),
        sa.Column("outcome", sa.Text(), nullable=False),
        sa.Column("device_event_id", sa.Uuid(), nullable=True),
        sa.Column("occurred_at", MOMENT, nullable=False),
        sa.Column("reason", sa.Text(), nullable=True),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.CheckConstraint(
            "action IN ('collect', 'deposit', 'handover', 'return', 'service', 'override', 'code_rejected', 'tamper')",
            name=op.f("ck_access_log_action"),
        ),
        sa.CheckConstraint(
            "actor_kind IN ('grant', 'user', 'device', 'override')",
            name=op.f("ck_access_log_actor_kind"),
        ),
        sa.ForeignKeyConstraint(
            ["device_event_id"],
            ["device_event.id"],
            name=op.f("fk_access_log_device_event_id_device_event"),
        ),
        sa.ForeignKeyConstraint(
            ["location_id"], ["location.id"], name=op.f("fk_access_log_location_id_location")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_access_log")),
    )
    op.create_index("ix_access_log_device_event_id", "access_log", ["device_event_id"])
    op.create_index(
        "ix_access_log_location_id_occurred_at", "access_log", ["location_id", "occurred_at"]
    )
    op.create_index("ix_access_log_occurred_at", "access_log", ["occurred_at"])
    op.create_index("ix_access_log_parcel_id", "access_log", ["parcel_id"])
    op.create_table(
        "custody_event",
        sa.Column("chain_order", sa.BigInteger(), sa.Identity(always=True), nullable=False),
        sa.Column("device_event_id", sa.Uuid(), nullable=True),
        sa.Column("parcel_id", sa.Uuid(), nullable=False),
        sa.Column("leg_id", sa.Uuid(), nullable=True),
        sa.Column("kind", sa.Text(), nullable=False),
        sa.Column("from_kind", sa.Text(), nullable=False),
        sa.Column("from_id", sa.Uuid(), nullable=False),
        sa.Column("to_kind", sa.Text(), nullable=False),
        sa.Column("to_id", sa.Uuid(), nullable=False),
        sa.Column("handover_id", sa.Uuid(), nullable=False),
        sa.Column("grant_id", sa.Uuid(), nullable=True),
        sa.Column("occurred_at", MOMENT, nullable=False),
        sa.Column("stated_at", MOMENT, nullable=True),
        sa.Column("lat_e7", sa.Integer(), nullable=True),
        sa.Column("lon_e7", sa.Integer(), nullable=True),
        sa.Column("accuracy_m", sa.BigInteger(), nullable=True),
        sa.Column("distance_m", sa.BigInteger(), nullable=True),
        sa.Column("manual", sa.Boolean(), nullable=False),
        sa.Column("corrects", sa.ARRAY(sa.Uuid()), nullable=False),
        sa.Column("resolver_user_id", sa.Uuid(), nullable=True),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("created_at", MOMENT, nullable=False),
        sa.CheckConstraint(
            "(kind = 'CORRECTIVE') = (resolver_user_id IS NOT NULL) AND (kind = 'CORRECTIVE') = (device_event_id IS NULL) AND (kind = 'CORRECTIVE') = (cardinality(corrects) > 0)",
            name=op.f("ck_custody_event_corrective"),
        ),
        sa.CheckConstraint(
            "from_kind IN ('SELLER', 'RIDER', 'LOCATION', 'COMPARTMENT', 'RECIPIENT', 'OPERATOR')",
            name=op.f("ck_custody_event_from_kind"),
        ),
        sa.CheckConstraint(
            "kind IN ('COLLECT', 'TRANSFER', 'DEPOSIT', 'HANDOVER', 'PUT_BACK', 'RETURN', 'RETURN_HANDOVER', 'TAKE_CUSTODY', 'MANUAL', 'CORRECTIVE')",
            name=op.f("ck_custody_event_kind"),
        ),
        sa.CheckConstraint(
            "to_kind IN ('SELLER', 'RIDER', 'LOCATION', 'COMPARTMENT', 'RECIPIENT', 'OPERATOR')",
            name=op.f("ck_custody_event_to_kind"),
        ),
        sa.CheckConstraint(
            "num_nonnulls(lat_e7, lon_e7, accuracy_m) IN (0, 3)",
            name=op.f("ck_custody_event_position"),
        ),
        sa.ForeignKeyConstraint(
            ["device_event_id"],
            ["device_event.id"],
            name=op.f("fk_custody_event_device_event_id_device_event"),
        ),
        sa.ForeignKeyConstraint(
            ["parcel_id"], ["parcel.id"], name=op.f("fk_custody_event_parcel_id_parcel")
        ),
        sa.ForeignKeyConstraint(
            ["resolver_user_id"], ["user.id"], name=op.f("fk_custody_event_resolver_user_id_user")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_custody_event")),
        sa.UniqueConstraint("chain_order", name=op.f("uq_custody_event_chain_order")),
        sa.UniqueConstraint("device_event_id", name=op.f("uq_custody_event_device_event_id")),
    )
    op.create_index("ix_custody_event_handover_id", "custody_event", ["handover_id"])
    op.create_index(
        "ix_custody_event_parcel_id_chain_order", "custody_event", ["parcel_id", "chain_order"]
    )
    op.create_table(
        "custody_exception",
        sa.Column("kind", sa.Text(), nullable=False),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column("parcel_id", sa.Uuid(), nullable=True),
        sa.Column("device_id", sa.Uuid(), nullable=True),
        sa.Column("device_event_ids", sa.ARRAY(sa.Uuid()), nullable=False),
        sa.Column("stray_event_id", sa.Uuid(), nullable=True),
        sa.Column("first_missing", sa.BigInteger(), nullable=True),
        sa.Column("last_missing", sa.BigInteger(), nullable=True),
        sa.Column("detail", sa.Text(), nullable=True),
        sa.Column("case_id", sa.Uuid(), nullable=True),
        sa.Column("reviewer_id", sa.Uuid(), nullable=True),
        sa.Column("ruling", sa.Text(), nullable=True),
        sa.Column("resolution", sa.Text(), nullable=True),
        sa.Column("resolved_by", sa.Uuid(), nullable=True),
        sa.Column("resolved_at", MOMENT, nullable=True),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("updated_at", MOMENT, nullable=False),
        sa.Column("created_at", MOMENT, nullable=False),
        sa.CheckConstraint(
            "kind IN ('not_holder', 'grant_reused', 'bad_grant', 'revoked_device', 'device_not_active', 'wrong_device', 'after_terminal', 'wrong_state', 'bad_time', 'quarantined', 'unconfirmed', 'contents_unknown', 'sequence_gap', 'missing_events')",
            name=op.f("ck_custody_exception_kind"),
        ),
        sa.CheckConstraint(
            "num_nonnulls(ruling, resolution, resolved_by, resolved_at) = CASE status WHEN 'resolved' THEN 4 ELSE 0 END",
            name=op.f("ck_custody_exception_resolved"),
        ),
        sa.CheckConstraint(
            "ruling IN ('accepted', 'rejected', 'noted')", name=op.f("ck_custody_exception_ruling")
        ),
        sa.CheckConstraint(
            "status IN ('open', 'in_review', 'escalated', 'resolved')",
            name=op.f("ck_custody_exception_status"),
        ),
        sa.ForeignKeyConstraint(
            ["device_id"], ["device.id"], name=op.f("fk_custody_exception_device_id_device")
        ),
        sa.ForeignKeyConstraint(
            ["resolved_by"], ["user.id"], name=op.f("fk_custody_exception_resolved_by_user")
        ),
        sa.ForeignKeyConstraint(
            ["reviewer_id"], ["user.id"], name=op.f("fk_custody_exception_reviewer_id_user")
        ),
        sa.ForeignKeyConstraint(
            ["stray_event_id"],
            ["stray_event.id"],
            name=op.f("fk_custody_exception_stray_event_id_stray_event"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_custody_exception")),
    )
    op.create_index("ix_custody_exception_created_at_id", "custody_exception", ["created_at", "id"])
    op.create_index("ix_custody_exception_device_id", "custody_exception", ["device_id"])
    op.create_index("ix_custody_exception_parcel_id", "custody_exception", ["parcel_id"])
    op.create_index(
        "ix_custody_exception_status_created_at_id",
        "custody_exception",
        ["status", "created_at", "id"],
    )
    op.create_index(
        "uq_custody_exception_device_alert",
        "custody_exception",
        ["device_id", "kind", sa.literal_column("coalesce(first_missing, 0)")],
        unique=True,
        postgresql_where=sa.text("kind IN ('sequence_gap', 'missing_events')"),
    )
    op.create_index(
        "uq_custody_exception_unconfirmed",
        "custody_exception",
        ["device_event_ids"],
        unique=True,
        postgresql_where=sa.text("kind = 'unconfirmed'"),
    )
    op.create_table(
        "device_event_outcome",
        sa.Column("device_event_id", sa.Uuid(), nullable=False),
        sa.Column("applied_state", sa.Text(), nullable=False),
        sa.Column("reason", sa.Text(), nullable=True),
        sa.Column("flags", sa.ARRAY(sa.Text()), nullable=False),
        sa.Column("own_flags", sa.ARRAY(sa.Text()), nullable=False),
        sa.Column("movement", sa.Text(), nullable=True),
        sa.Column("reported_by", sa.Text(), nullable=True),
        sa.Column("parcel_id", sa.Uuid(), nullable=True),
        sa.Column("handover_id", sa.Uuid(), nullable=True),
        sa.Column("previous_effective_at", MOMENT, nullable=True),
        sa.Column("effective_at", MOMENT, nullable=True),
        sa.Column("received_at", MOMENT, nullable=False),
        sa.Column("judged_at", MOMENT, nullable=True),
        sa.Column("applied_at", MOMENT, nullable=True),
        sa.Column("awaiting_confirmation", sa.Boolean(), nullable=False),
        sa.Column("confirmed_at", MOMENT, nullable=True),
        sa.CheckConstraint(
            "NOT awaiting_confirmation OR (applied_state = 'applied' AND confirmed_at IS NULL)",
            name=op.f("ck_device_event_outcome_awaiting"),
        ),
        sa.CheckConstraint(
            "applied_at IS NULL OR applied_state = 'applied'",
            name=op.f("ck_device_event_outcome_applied"),
        ),
        sa.CheckConstraint(
            "applied_state IN ('received', 'applied', 'duplicate', 'pending', 'conflict', 'quarantined', 'resolved')",
            name=op.f("ck_device_event_outcome_applied_state"),
        ),
        sa.CheckConstraint(
            "num_nonnulls(parcel_id, handover_id) IN (0, 2) AND (applied_state <> 'pending' OR parcel_id IS NOT NULL)",
            name=op.f("ck_device_event_outcome_names_parcel"),
        ),
        sa.ForeignKeyConstraint(
            ["device_event_id"],
            ["device_event.id"],
            name=op.f("fk_device_event_outcome_device_event_id_device_event"),
        ),
        sa.PrimaryKeyConstraint("device_event_id", name=op.f("pk_device_event_outcome")),
    )
    op.create_index(
        "ix_device_event_outcome_pending",
        "device_event_outcome",
        ["parcel_id"],
        postgresql_where=sa.text("applied_state = 'pending'"),
    )
    op.create_index(
        "ix_device_event_outcome_pending_since",
        "device_event_outcome",
        ["received_at"],
        postgresql_where=sa.text("applied_state = 'pending'"),
    )
    op.create_index(
        "ix_device_event_outcome_unconfirmed",
        "device_event_outcome",
        ["applied_at"],
        postgresql_where=sa.text("awaiting_confirmation"),
    )

    for table in ("device", "device_event_outcome", "custody_exception"):
        allow_insert_update(table)
    for table in ("device_event", "stray_event", "device_gap", "custody_event", "access_log"):
        make_append_only(table)


def downgrade() -> None:
    op.drop_table("access_log")
    op.drop_table("custody_exception")
    op.drop_table("custody_event")
    op.drop_table("device_event_outcome")
    op.drop_table("device_gap")
    op.drop_table("stray_event")
    op.drop_table("device_event")
    op.drop_table("device")
