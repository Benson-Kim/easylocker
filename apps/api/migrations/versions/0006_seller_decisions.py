"""Decisions about sellers, documents, and the parcel a place is held for

Revision ID: 0006
Revises: 0005
"""

import sqlalchemy as sa
from alembic import op

from app.shared.table_access import allow_insert_update, make_append_only

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None

MOMENT = sa.DateTime(timezone=True)


def upgrade() -> None:
    op.create_table(
        "organisation_decision",
        sa.Column("organisation_version", sa.Integer(), nullable=False),
        sa.Column("decision", sa.Text(), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("decided_by", sa.Uuid(), nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organisation_id", sa.Uuid(), nullable=False),
        sa.Column("created_at", MOMENT, nullable=False),
        sa.CheckConstraint(
            "decision IN ('approved', 'rejected', 'suspended', 'reinstated')",
            name=op.f("ck_organisation_decision_decision"),
        ),
        sa.CheckConstraint("reason <> ''", name=op.f("ck_organisation_decision_reason")),
        sa.ForeignKeyConstraint(
            ["organisation_id"],
            ["organisation.id"],
            name="fk_organisation_decision_organisation_id_organisation",
        ),
        sa.ForeignKeyConstraint(
            ["decided_by"], ["user.id"], name="fk_organisation_decision_decided_by_user"
        ),
        sa.PrimaryKeyConstraint("id", name="pk_organisation_decision"),
        sa.UniqueConstraint(
            "organisation_id",
            "organisation_version",
            name="uq_organisation_decision_organisation_id_organisation_version",
        ),
    )
    make_append_only("organisation_decision")

    op.create_table(
        "document",
        sa.Column("kind", sa.Text(), nullable=False),
        sa.Column("object_key", sa.Text(), nullable=False),
        sa.Column("content_sha256", sa.LargeBinary(), nullable=False),
        sa.Column("mime", sa.Text(), nullable=False),
        sa.Column("size_bytes", sa.Integer(), nullable=False),
        sa.Column("review_status", sa.Text(), nullable=False),
        sa.Column("reviewed_by", sa.Uuid(), nullable=True),
        sa.Column("expires_on", sa.Date(), nullable=True),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("organisation_id", sa.Uuid(), nullable=False),
        sa.Column("updated_at", MOMENT, nullable=False),
        sa.Column("created_at", MOMENT, nullable=False),
        sa.CheckConstraint(
            "kind IN ('kyc', 'licence', 'insurance', 'permit', 'contract', 'evidence')",
            name=op.f("ck_document_kind"),
        ),
        sa.CheckConstraint(
            "review_status IN ('pending', 'accepted', 'rejected')",
            name=op.f("ck_document_review_status"),
        ),
        sa.CheckConstraint(
            "(review_status = 'pending') = (reviewed_by IS NULL)",
            name=op.f("ck_document_reviewed"),
        ),
        sa.CheckConstraint(
            "octet_length(content_sha256) = 32", name=op.f("ck_document_content_sha256")
        ),
        sa.CheckConstraint("size_bytes > 0", name=op.f("ck_document_size_bytes")),
        sa.ForeignKeyConstraint(
            ["organisation_id"],
            ["organisation.id"],
            name="fk_document_organisation_id_organisation",
        ),
        sa.ForeignKeyConstraint(
            ["reviewed_by"], ["user.id"], name="fk_document_reviewed_by_user"
        ),
        sa.PrimaryKeyConstraint("id", name="pk_document"),
        sa.UniqueConstraint("object_key", name="uq_document_object_key"),
    )
    op.create_index(
        "ix_document_organisation_id_created_at_id",
        "document",
        ["organisation_id", "created_at", "id"],
    )
    allow_insert_update("document")

    op.create_index(
        "ix_organisation_kind_status_created_at_id",
        "organisation",
        ["kind", "status", "created_at", "id"],
    )
    op.create_foreign_key(
        "fk_capacity_hold_parcel_id_parcel",
        "capacity_hold",
        "parcel",
        ["parcel_id"],
        ["id"],
        postgresql_not_valid=True,
    )


def downgrade() -> None:
    op.drop_constraint("fk_capacity_hold_parcel_id_parcel", "capacity_hold", type_="foreignkey")
    op.drop_index("ix_organisation_kind_status_created_at_id", "organisation")
    op.drop_table("document")
    op.drop_table("organisation_decision")
