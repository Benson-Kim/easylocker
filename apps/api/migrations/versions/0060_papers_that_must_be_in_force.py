"""The papers of places, carriers and riders

Revision ID: 0060
Revises: 0044
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

from app.shared.table_access import allow_insert_update

revision = "0060"
down_revision = "0044"
branch_labels = None
depends_on = None

MOMENT = sa.DateTime(timezone=True)
PAPERS = "compliance_paper"
PEOPLE = ("owner_id", "added_by", "checked_by", "ended_by")
ALLOWED = {
    "subject_kind": ("location", "organisation", "rider"),
    "kind": (
        "business_permit",
        "hosting_agreement",
        "courier_licence",
        "carrier_agreement",
        "liability_insurance",
        "compliance_certificate",
        "riding_licence",
        "motor_insurance",
        "no_motor",
    ),
    "status": ("waiting", "checked", "refused", "withdrawn"),
    "checked_how": ("issuers_list", "asked_issuer", "original_seen"),
    "vehicle_kind": ("motorcycle", "three_wheeler", "light_vehicle"),
}


def upgrade() -> None:
    op.create_table(
        PAPERS,
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("subject_kind", sa.Text(), nullable=False),
        sa.Column("subject_id", sa.Uuid(), nullable=False),
        sa.Column("kind", sa.Text(), nullable=False),
        sa.Column("number", sa.Text(), nullable=False),
        sa.Column("number_key", sa.Text(), nullable=False),
        sa.Column("issuer", sa.Text(), nullable=False),
        sa.Column("holder_name", sa.Text(), nullable=False),
        sa.Column("valid_from", sa.Date(), nullable=False),
        sa.Column("valid_to", sa.Date(), nullable=False),
        sa.Column("file_reference", sa.Text(), nullable=False),
        sa.Column("licence_classes", postgresql.ARRAY(sa.Text()), nullable=False),
        sa.Column("vehicle_kind", sa.Text(), nullable=True),
        sa.Column("vehicle_registration", sa.Text(), nullable=True),
        sa.Column("covers_delivery", sa.Boolean(), nullable=True),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column("owner_id", sa.Uuid(), nullable=False),
        sa.Column("added_by", sa.Uuid(), nullable=False),
        sa.Column("checked_by", sa.Uuid(), nullable=True),
        sa.Column("checked_at", MOMENT, nullable=True),
        sa.Column("checked_how", sa.Text(), nullable=True),
        sa.Column("last_confirmed_at", MOMENT, nullable=True),
        sa.Column("ended_by", sa.Uuid(), nullable=True),
        sa.Column("ended_at", MOMENT, nullable=True),
        sa.Column("end_reason", sa.Text(), nullable=True),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("created_at", MOMENT, nullable=False),
        sa.Column("updated_at", MOMENT, nullable=False),
        *(
            sa.CheckConstraint(
                f"{column} IN ({', '.join(repr(value) for value in values)})",
                name=op.f(f"ck_compliance_paper_{column}"),
            )
            for column, values in ALLOWED.items()
        ),
        sa.CheckConstraint("valid_to >= valid_from", name=op.f("ck_compliance_paper_dates")),
        sa.CheckConstraint(
            "num_nonnulls(checked_by, checked_at, checked_how, last_confirmed_at) IN (0, 4)"
            " AND (status NOT IN ('checked', 'withdrawn') OR checked_by IS NOT NULL)",
            name=op.f("ck_compliance_paper_checked"),
        ),
        sa.CheckConstraint(
            "checked_by <> added_by AND checked_by <> subject_id AND added_by <> subject_id",
            name=op.f("ck_compliance_paper_somebody_else"),
        ),
        sa.CheckConstraint(
            "num_nonnulls(ended_by, ended_at, end_reason)"
            " = CASE WHEN status IN ('refused', 'withdrawn') THEN 3 ELSE 0 END",
            name=op.f("ck_compliance_paper_ended"),
        ),
        sa.CheckConstraint(
            "(kind = 'riding_licence') = (cardinality(licence_classes) > 0)"
            " AND licence_classes <@ ARRAY['A1', 'A2', 'A3', 'B1', 'B2', 'B3', 'C1', 'C']",
            name=op.f("ck_compliance_paper_classes"),
        ),
        sa.CheckConstraint(
            "(kind = 'motor_insurance') = (vehicle_kind IS NOT NULL)"
            " AND (vehicle_kind IS NULL) = (vehicle_registration IS NULL)"
            " AND (vehicle_kind IS NULL) = (covers_delivery IS NULL)",
            name=op.f("ck_compliance_paper_vehicle"),
        ),
        *(
            sa.ForeignKeyConstraint(
                [column], ["user.id"], name=op.f(f"fk_compliance_paper_{column}_user")
            )
            for column in PEOPLE
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_compliance_paper")),
    )
    op.create_index(
        "ix_compliance_paper_in_force",
        PAPERS,
        ["kind", "subject_id", "valid_to"],
        postgresql_where=sa.text("status = 'checked'"),
    )
    op.create_index("ix_compliance_paper_number", PAPERS, ["kind", "number_key"])
    op.create_index(
        op.f("ix_compliance_paper_status_valid_to_id"), PAPERS, ["status", "valid_to", "id"]
    )
    op.create_index(op.f("ix_compliance_paper_subject_id"), PAPERS, ["subject_id"])
    allow_insert_update(PAPERS)


def downgrade() -> None:
    op.drop_table(PAPERS)
