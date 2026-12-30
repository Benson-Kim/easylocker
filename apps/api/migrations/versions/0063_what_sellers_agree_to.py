"""What sellers agree to: each text that was in force, and who agreed to it

Revision ID: 0063
Revises: 0062
"""

import sqlalchemy as sa
from alembic import op

from app.shared.table_access import allow_insert_update, make_append_only

revision = "0063"
down_revision = "0062"
branch_labels = None
depends_on = None

MOMENT = sa.DateTime(timezone=True)
TERMS, ACCEPTANCE = "terms", "terms_acceptance"
PEOPLE = ("written_by", "published_by", "withdrawn_by")


def _create_terms() -> None:
    op.create_table(
        TERMS,
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("text_en", sa.Text(), nullable=False),
        sa.Column("text_sw", sa.Text(), nullable=False),
        sa.Column("what_changed", sa.Text(), nullable=False),
        sa.Column("approved_reference", sa.Text(), nullable=False),
        sa.Column("wanted_start", MOMENT, nullable=True),
        sa.Column("written_by", sa.Uuid(), nullable=False),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column("number", sa.Integer(), nullable=True),
        sa.Column("starts_at", MOMENT, nullable=True),
        sa.Column("published_by", sa.Uuid(), nullable=True),
        sa.Column("published_at", MOMENT, nullable=True),
        sa.Column("withdrawn_by", sa.Uuid(), nullable=True),
        sa.Column("withdrawn_at", MOMENT, nullable=True),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("created_at", MOMENT, nullable=False),
        sa.Column("updated_at", MOMENT, nullable=False),
        sa.CheckConstraint(
            "status IN ('draft', 'published', 'withdrawn')", name=op.f("ck_terms_status")
        ),
        sa.CheckConstraint("published_by <> written_by", name=op.f("ck_terms_two_people")),
        sa.CheckConstraint(
            "num_nonnulls(number, starts_at, published_by, published_at) IN (0, 4)"
            " AND (status <> 'published' OR number IS NOT NULL)"
            " AND (status <> 'draft' OR number IS NULL)",
            name=op.f("ck_terms_published"),
        ),
        sa.CheckConstraint(
            "num_nonnulls(withdrawn_by, withdrawn_at)"
            " = CASE WHEN status = 'withdrawn' THEN 2 ELSE 0 END",
            name=op.f("ck_terms_withdrawn"),
        ),
        *(
            sa.ForeignKeyConstraint([column], ["user.id"], name=op.f(f"fk_terms_{column}_user"))
            for column in PEOPLE
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_terms")),
        sa.UniqueConstraint("number", name=op.f("uq_terms_number")),
    )
    op.create_index(
        "uq_terms_draft",
        TERMS,
        ["status"],
        unique=True,
        postgresql_where=sa.text("status = 'draft'"),
    )
    op.create_index(
        "ix_terms_in_force",
        TERMS,
        ["starts_at"],
        postgresql_where=sa.text("status = 'published'"),
    )
    op.create_index(op.f("ix_terms_created_at_id"), TERMS, ["created_at", "id"])
    allow_insert_update(TERMS)


def _create_acceptance() -> None:
    op.create_table(
        ACCEPTANCE,
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organisation_id", sa.Uuid(), nullable=False),
        sa.Column("terms_id", sa.Uuid(), nullable=False),
        sa.Column("accepted_by", sa.Uuid(), nullable=False),
        sa.Column("language", sa.Text(), nullable=False),
        sa.Column("digest", sa.Text(), nullable=False),
        sa.Column("created_at", MOMENT, nullable=False),
        sa.CheckConstraint("language IN ('en', 'sw')", name=op.f("ck_terms_acceptance_language")),
        sa.CheckConstraint("digest ~ '^[0-9a-f]{64}$'", name=op.f("ck_terms_acceptance_digest")),
        sa.ForeignKeyConstraint(
            ["organisation_id"],
            ["organisation.id"],
            name=op.f("fk_terms_acceptance_organisation_id_organisation"),
        ),
        sa.ForeignKeyConstraint(
            ["terms_id"], ["terms.id"], name=op.f("fk_terms_acceptance_terms_id_terms")
        ),
        sa.ForeignKeyConstraint(
            ["accepted_by"], ["user.id"], name=op.f("fk_terms_acceptance_accepted_by_user")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_terms_acceptance")),
        sa.UniqueConstraint(
            "organisation_id",
            "terms_id",
            name=op.f("uq_terms_acceptance_organisation_id_terms_id"),
        ),
    )
    op.create_index(
        op.f("ix_terms_acceptance_organisation_id_created_at_id"),
        ACCEPTANCE,
        ["organisation_id", "created_at", "id"],
    )
    make_append_only(ACCEPTANCE)


def upgrade() -> None:
    _create_terms()
    _create_acceptance()


def downgrade() -> None:
    op.drop_table(ACCEPTANCE)
    op.drop_table(TERMS)
