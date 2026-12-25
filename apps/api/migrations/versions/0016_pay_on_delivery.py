"""What recipients owe sellers on delivery, and the till they pay to

Revision ID: 0016
Revises: 0015
"""

import sqlalchemy as sa
from alembic import op

from app.shared.table_access import allow_insert_update

revision = "0016"
down_revision = "0015"
branch_labels = None
depends_on = None

MOMENT = sa.DateTime(timezone=True)
TILL = "~ '^[1-9][0-9]{4,6}$'"


def upgrade() -> None:
    op.create_table(
        "seller_profile",
        sa.Column("organisation_id", sa.Uuid(), nullable=False),
        sa.Column("default_till", sa.Text(), nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("updated_at", MOMENT, nullable=False),
        sa.Column("created_at", MOMENT, nullable=False),
        sa.CheckConstraint(f"default_till {TILL}", name=op.f("ck_seller_profile_default_till")),
        sa.ForeignKeyConstraint(
            ["organisation_id"],
            ["organisation.id"],
            name=op.f("fk_seller_profile_organisation_id_organisation"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_seller_profile")),
        sa.UniqueConstraint("organisation_id", name=op.f("uq_seller_profile_organisation_id")),
    )
    allow_insert_update("seller_profile")
    _create_records()
    allow_insert_update("cod_record")
    op.execute(
        "INSERT INTO cod_record (id, seller_organisation_id, parcel_id, expected, currency,"
        " status, version, created_at, updated_at)"
        " SELECT gen_random_uuid(), seller_organisation_id, id, cod_expected, currency,"
        " 'EXPECTED', 1, created_at, now() FROM parcel WHERE cod_expected > 0"
    )


def _create_records() -> None:
    op.create_table(
        "cod_record",
        sa.Column("seller_organisation_id", sa.Uuid(), nullable=False),
        sa.Column("parcel_id", sa.Uuid(), nullable=False),
        sa.Column("expected", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("currency", sa.CHAR(length=3), nullable=False),
        sa.Column("payee_till", sa.Text(), nullable=True),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column("claimed_at", MOMENT, nullable=True),
        sa.Column("claim_event_id", sa.Uuid(), nullable=True),
        sa.Column("seller_reminded_at", MOMENT, nullable=True),
        sa.Column("recipient_told_at", MOMENT, nullable=True),
        sa.Column("with_support_since", MOMENT, nullable=True),
        sa.Column("confirmed_at", MOMENT, nullable=True),
        sa.Column("confirmed_by_kind", sa.Text(), nullable=True),
        sa.Column("confirmed_by_id", sa.Uuid(), nullable=True),
        sa.Column("disputed_at", MOMENT, nullable=True),
        sa.Column("disputed_by_id", sa.Uuid(), nullable=True),
        sa.Column("waived_at", MOMENT, nullable=True),
        sa.Column("waived_by_id", sa.Uuid(), nullable=True),
        sa.Column("waive_reason", sa.Text(), nullable=True),
        sa.Column("waive_note", sa.Text(), nullable=True),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("updated_at", MOMENT, nullable=False),
        sa.Column("created_at", MOMENT, nullable=False),
        sa.CheckConstraint(
            "status IN ('EXPECTED', 'CLAIMED_PAID', 'CONFIRMED', 'DISPUTED', 'WAIVED')",
            name=op.f("ck_cod_record_status"),
        ),
        sa.CheckConstraint(
            "confirmed_by_kind IN ('seller_session', 'seller_ussd', 'till_integration')",
            name=op.f("ck_cod_record_confirmed_by_kind"),
        ),
        sa.CheckConstraint(
            "waive_reason IN ('PAID_ANOTHER_WAY', 'AGREED_WITH_RECIPIENT', 'WRONG_AMOUNT',"
            " 'OTHER')",
            name=op.f("ck_cod_record_waive_reason"),
        ),
        sa.CheckConstraint("expected > 0", name=op.f("ck_cod_record_expected")),
        sa.CheckConstraint(f"payee_till {TILL}", name=op.f("ck_cod_record_payee_till")),
        sa.CheckConstraint(
            "(claimed_at IS NULL) = (claim_event_id IS NULL)"
            " AND (status <> 'EXPECTED' OR claimed_at IS NULL)"
            " AND (status NOT IN ('CLAIMED_PAID', 'DISPUTED') OR claimed_at IS NOT NULL)",
            name=op.f("ck_cod_record_claimed"),
        ),
        sa.CheckConstraint(
            "(status = 'CONFIRMED') = (confirmed_at IS NOT NULL)"
            " AND (confirmed_at IS NULL) = (confirmed_by_kind IS NULL)"
            " AND (confirmed_by_kind IS NULL OR confirmed_by_kind = 'till_integration'"
            " OR confirmed_by_id IS NOT NULL)",
            name=op.f("ck_cod_record_confirmed"),
        ),
        sa.CheckConstraint(
            "(status <> 'DISPUTED' OR disputed_at IS NOT NULL)"
            " AND (disputed_at IS NULL) = (disputed_by_id IS NULL)",
            name=op.f("ck_cod_record_disputed"),
        ),
        sa.CheckConstraint(
            "(status = 'WAIVED') = (waived_at IS NOT NULL)"
            " AND num_nulls(waived_at, waived_by_id, waive_reason) IN (0, 3)",
            name=op.f("ck_cod_record_waived"),
        ),
        sa.ForeignKeyConstraint(
            ["seller_organisation_id"],
            ["organisation.id"],
            name=op.f("fk_cod_record_seller_organisation_id_organisation"),
        ),
        sa.ForeignKeyConstraint(
            ["parcel_id"], ["parcel.id"], name=op.f("fk_cod_record_parcel_id_parcel")
        ),
        *(
            sa.ForeignKeyConstraint(
                [column], ["user.id"], name=op.f(f"fk_cod_record_{column}_user")
            )
            for column in ("confirmed_by_id", "disputed_by_id", "waived_by_id")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_cod_record")),
        sa.UniqueConstraint("parcel_id", name=op.f("uq_cod_record_parcel_id")),
    )
    op.create_index(
        op.f("ix_cod_record_seller_organisation_id_status_created_at_id"),
        "cod_record",
        ["seller_organisation_id", "status", "created_at", "id"],
    )
    op.create_index(
        "ix_cod_record_unsettled",
        "cod_record",
        ["created_at", "id"],
        postgresql_where=sa.text("status IN ('EXPECTED', 'CLAIMED_PAID', 'DISPUTED')"),
    )
    op.create_index(
        "ix_cod_record_unanswered",
        "cod_record",
        ["claimed_at"],
        postgresql_where=sa.text("status = 'CLAIMED_PAID'"),
    )


def downgrade() -> None:
    op.drop_table("cod_record")
    op.drop_table("seller_profile")
