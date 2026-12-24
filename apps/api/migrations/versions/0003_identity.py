"""People, roles, organisations, memberships, sessions and sign-in codes

Revision ID: 0003
Revises: 0002
"""
from uuid import NAMESPACE_URL, uuid5

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

from app.shared.table_access import allow_insert_update, allow_read

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None

MOMENT = sa.DateTime(timezone=True)
KINDS = "('operator', 'seller', 'carrier', 'point_host', 'site_host')"
PLACEMENTS = {
    "system_admin": ["operator"],
    "operations": ["operator"],
    "support": ["operator"],
    "finance": ["operator"],
    "maintenance": ["operator"],
    "seller_admin": ["seller"],
    "seller_staff": ["seller"],
    "carrier_dispatcher": ["carrier"],
    "rider": ["seller", "carrier", "operator"],
    "point_staff": ["point_host"],
}


def upgrade() -> None:
    op.create_table(
        "user",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("phone", sa.Text(), nullable=True),
        sa.Column("email", sa.Text(), nullable=True),
        sa.Column("password_hash", sa.Text(), nullable=True),
        sa.Column("full_name", sa.Text(), nullable=False),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column("failed_logins", sa.Integer(), nullable=False),
        sa.Column("locked_until", MOMENT, nullable=True),
        sa.Column("last_login_at", MOMENT, nullable=True),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("created_at", MOMENT, nullable=False),
        sa.Column("updated_at", MOMENT, nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_user"),
        sa.UniqueConstraint("phone", name="uq_user_phone"),
        sa.UniqueConstraint("email", name="uq_user_email"),
        sa.CheckConstraint("status IN ('active', 'locked', 'disabled')", name=op.f("ck_user_status")),
        sa.CheckConstraint("phone IS NOT NULL OR email IS NOT NULL", name=op.f("ck_user_reachable")),
        sa.CheckConstraint(r"phone ~ '^\+[1-9][0-9]{7,14}$'", name=op.f("ck_user_phone_e164")),
        sa.CheckConstraint("email = lower(email)", name=op.f("ck_user_email_lower_case")),
        sa.CheckConstraint("failed_logins >= 0", name=op.f("ck_user_failed_logins")),
        sa.CheckConstraint(
            "(status = 'locked') = (locked_until IS NOT NULL)", name=op.f("ck_user_lock_ends")
        ),
    )
    allow_insert_update('"user"')

    roles = op.create_table(
        "role",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("key", sa.Text(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_role"),
        sa.UniqueConstraint("key", name="uq_role_key"),
        sa.CheckConstraint(
            "key IN (" + ", ".join(f"'{key}'" for key in PLACEMENTS) + ")", name=op.f("ck_role_key")
        ),
    )
    allow_read("role")

    placements = op.create_table(
        "role_placement",
        sa.Column("role_id", sa.Uuid(), nullable=False),
        sa.Column("organisation_kind", sa.Text(), nullable=False),
        sa.PrimaryKeyConstraint("role_id", "organisation_kind", name="pk_role_placement"),
        sa.ForeignKeyConstraint(["role_id"], ["role.id"], name="fk_role_placement_role_id_role"),
        sa.CheckConstraint(f"organisation_kind IN {KINDS}", name=op.f("ck_role_placement_kind")),
    )
    allow_read("role_placement")

    ids = {key: uuid5(NAMESPACE_URL, f"role:{key}") for key in PLACEMENTS}
    op.bulk_insert(roles, [{"id": role_id, "key": key} for key, role_id in ids.items()])
    op.bulk_insert(
        placements,
        [
            {"role_id": ids[key], "organisation_kind": kind}
            for key, kinds in PLACEMENTS.items()
            for kind in kinds
        ],
    )

    op.create_table(
        "organisation",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("kind", sa.Text(), nullable=False),
        sa.Column("code", sa.Text(), nullable=False),
        sa.Column("legal_type", sa.Text(), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("tax_id_ciphertext", sa.LargeBinary(), nullable=True),
        sa.Column("tax_id_blind_index", sa.LargeBinary(), nullable=True),
        sa.Column("country", sa.Text(), nullable=False),
        sa.Column("phone", sa.Text(), nullable=False),
        sa.Column("email", sa.Text(), nullable=True),
        sa.Column("address", sa.Text(), nullable=True),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column("kyc_level", sa.Integer(), nullable=False),
        sa.Column("limits", postgresql.JSONB(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("created_at", MOMENT, nullable=False),
        sa.Column("updated_at", MOMENT, nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_organisation"),
        sa.UniqueConstraint("kind", "code", name="uq_organisation_kind_code"),
        sa.UniqueConstraint("id", "kind", name="uq_organisation_id_kind"),
        sa.UniqueConstraint(
            "tax_id_blind_index",
            "kind",
            "legal_type",
            "country",
            name="uq_organisation_tax_id_blind_index_kind_legal_type_country",
        ),
        sa.CheckConstraint(f"kind IN {KINDS}", name=op.f("ck_organisation_kind")),
        sa.CheckConstraint(
            "legal_type IN ('individual', 'business')", name=op.f("ck_organisation_legal_type")
        ),
        sa.CheckConstraint(
            "status IN ('pending', 'active', 'suspended', 'closed')",
            name=op.f("ck_organisation_status"),
        ),
        sa.CheckConstraint("country ~ '^[A-Z]{2}$'", name=op.f("ck_organisation_country")),
        sa.CheckConstraint("kyc_level >= 0", name=op.f("ck_organisation_kyc_level")),
        sa.CheckConstraint(
            "(tax_id_ciphertext IS NULL) = (tax_id_blind_index IS NULL)",
            name=op.f("ck_organisation_tax_id_indexed"),
        ),
    )
    op.create_index(
        "uq_organisation_operator",
        "organisation",
        ["kind"],
        unique=True,
        postgresql_where=sa.text("kind = 'operator'"),
    )
    allow_insert_update("organisation")

    op.create_table(
        "organisation_member",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organisation_id", sa.Uuid(), nullable=False),
        sa.Column("organisation_kind", sa.Text(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("role_id", sa.Uuid(), nullable=False),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column("invited_name", sa.Text(), nullable=True),
        sa.Column("invited_phone", sa.Text(), nullable=True),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("created_at", MOMENT, nullable=False),
        sa.Column("updated_at", MOMENT, nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_organisation_member"),
        sa.UniqueConstraint(
            "organisation_id",
            "user_id",
            "role_id",
            name="uq_organisation_member_organisation_id_user_id_role_id",
        ),
        sa.ForeignKeyConstraint(
            ["organisation_id", "organisation_kind"],
            ["organisation.id", "organisation.kind"],
            name="fk_organisation_member_organisation_id_organisation_kin_42e1",
        ),
        sa.ForeignKeyConstraint(
            ["role_id", "organisation_kind"],
            ["role_placement.role_id", "role_placement.organisation_kind"],
            name="fk_organisation_member_role_id_organisation_kind_role_placement",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"], ["user.id"], name="fk_organisation_member_user_id_user"
        ),
        sa.CheckConstraint(
            "status IN ('invited', 'active', 'removed')", name=op.f("ck_organisation_member_status")
        ),
        sa.CheckConstraint(
            "(invited_name IS NULL) = (invited_phone IS NULL)"
            " AND (status <> 'invited' OR invited_name IS NOT NULL)"
            " AND (status <> 'active' OR invited_name IS NULL)",
            name=op.f("ck_organisation_member_invitee_kept_until_accepted"),
        ),
    )
    op.create_index(
        "ix_organisation_member_organisation_id_created_at_id",
        "organisation_member",
        ["organisation_id", "created_at", "id"],
    )
    op.create_index("ix_organisation_member_user_id", "organisation_member", ["user_id"])
    allow_insert_update("organisation_member")

    op.create_table(
        "session",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("organisation_id", sa.Uuid(), nullable=True),
        sa.Column("token_hash", sa.LargeBinary(), nullable=False),
        sa.Column("method", sa.Text(), nullable=False),
        sa.Column("created_ip", postgresql.INET(), nullable=True),
        sa.Column("expires_at", MOMENT, nullable=False),
        sa.Column("first_used_at", MOMENT, nullable=True),
        sa.Column("revoked_at", MOMENT, nullable=True),
        sa.Column("created_at", MOMENT, nullable=False),
        sa.Column("updated_at", MOMENT, nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_session"),
        sa.UniqueConstraint("token_hash", name="uq_session_token_hash"),
        sa.ForeignKeyConstraint(["user_id"], ["user.id"], name="fk_session_user_id_user"),
        sa.ForeignKeyConstraint(
            ["organisation_id"], ["organisation.id"], name="fk_session_organisation_id_organisation"
        ),
        sa.CheckConstraint("method IN ('password', 'code')", name=op.f("ck_session_method")),
        sa.CheckConstraint(
            "octet_length(token_hash) = 32", name=op.f("ck_session_token_hash_length")
        ),
    )
    op.create_index("ix_session_user_id", "session", ["user_id"])
    op.create_index("ix_session_expires_at", "session", ["expires_at"])
    allow_insert_update("session")

    op.create_table(
        "login_code",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("code_hmac", sa.LargeBinary(), nullable=False),
        sa.Column("expires_at", MOMENT, nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False),
        sa.Column("consumed_at", MOMENT, nullable=True),
        sa.Column("created_at", MOMENT, nullable=False),
        sa.Column("updated_at", MOMENT, nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_login_code"),
        sa.ForeignKeyConstraint(["user_id"], ["user.id"], name="fk_login_code_user_id_user"),
        sa.CheckConstraint(
            "octet_length(code_hmac) = 32", name=op.f("ck_login_code_code_hmac_length")
        ),
        sa.CheckConstraint("attempts BETWEEN 0 AND 5", name=op.f("ck_login_code_attempts")),
    )
    op.create_index(
        "uq_login_code_live",
        "login_code",
        ["user_id"],
        unique=True,
        postgresql_where=sa.text("consumed_at IS NULL"),
    )
    allow_insert_update("login_code")


def downgrade() -> None:
    op.drop_table("login_code")
    op.drop_table("session")
    op.drop_table("organisation_member")
    op.drop_table("organisation")
    op.drop_table("role_placement")
    op.drop_table("role")
    op.drop_table("user")
