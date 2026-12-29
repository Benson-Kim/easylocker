"""What is claimed for a parcel, who told us, who decides, and what was paid

Revision ID: 0039
Revises: 0038
"""

import sqlalchemy as sa
from alembic import op

from app.shared.table_access import allow_insert_update, make_append_only

revision = "0039"
down_revision = "0038"
branch_labels = None
depends_on = None

MOMENT = sa.DateTime(timezone=True)
AMOUNT = sa.Numeric(12, 2)
CLAIM, NOTE, PAYMENT = "claim", "claim_note", "claim_payment"
STILL_OPEN = "status NOT IN ('refused', 'paid', 'closed')"
SIDES = "'seller', 'buyer', 'system'"
ALLOWED = {
    "kind": "'lost', 'damaged', 'missing_goods'",
    "told_by": SIDES,
    "status": "'open', 'ready', 'prepared', 'half_decided', 'approved', 'refused', 'paid',"
    " 'closed'",
    "not_paid": "'refused_goods', 'false_contents', 'badly_packed', 'not_with_us', 'no_loss',"
    " 'not_shown'",
    "no_limit": "'theft_by_our_side', 'on_purpose', 'gross_carelessness', 'no_right_code'",
    "terms_of": "'ours', 'carrier'",
    "look_because": "'paid_in_doubt', 'told_after_payment', 'found_after_decision'",
}
STEPS = (
    "'told', 'papers', 'prepared', 'sent_back', 'agreed', 'approved', 'refused', 'objected',"
    " 'closed', 'paid', 'looked'"
)
TEXT, UUID = sa.Text(), sa.Uuid()
COLUMNS = (
    ("id", UUID, False),
    ("organisation_id", UUID, False),
    ("parcel_id", UUID, False),
    ("kind", TEXT, False),
    ("told_by", TEXT, False),
    ("told_at", MOMENT, False),
    ("status", TEXT, False),
    ("declared_value", AMOUNT, True),
    ("limit_at_booking", AMOUNT, True),
    ("price_paid", AMOUNT, False),
    ("currency", TEXT, False),
    ("terms_id", UUID, True),
    ("is_sealed", sa.Boolean(), False),
    ("wall_at", MOMENT, False),
    ("alarm_at", MOMENT, False),
    ("due_at", MOMENT, True),
    ("chased_for", MOMENT, True),
    ("incident_id", UUID, True),
    ("papers_at", MOMENT, True),
    ("decide_by", MOMENT, True),
    ("proven_value", AMOUNT, True),
    ("not_paid", TEXT, True),
    ("no_limit", TEXT, True),
    ("terms_of", TEXT, True),
    ("carrier_terms", TEXT, True),
    ("reason", TEXT, True),
    ("evidence", TEXT, True),
    ("goods", AMOUNT, True),
    ("price", AMOUNT, True),
    ("prepared_by", UUID, True),
    ("decided_by", UUID, True),
    ("second_by", UUID, True),
    ("decided_at", MOMENT, True),
    ("pay_by", MOMENT, True),
    ("had_a_part", sa.ARRAY(sa.Uuid()), False),
    ("look_because", TEXT, True),
    ("version", sa.Integer(), False),
    ("created_at", MOMENT, False),
    ("updated_at", MOMENT, False),
)
REFERENCES = {
    "organisation_id": "organisation",
    "parcel_id": "parcel",
    "terms_id": "terms",
    "prepared_by": "user",
    "decided_by": "user",
    "second_by": "user",
}


def _references(table: str, columns: dict[str, str]) -> list[sa.ForeignKeyConstraint]:
    return [
        sa.ForeignKeyConstraint(
            [column], [f"{to}.id"], name=op.f(f"fk_{table}_{column}_{to}")
        )
        for column, to in columns.items()
    ]


def _create_claim() -> None:
    op.create_table(
        CLAIM,
        *(sa.Column(name, kind, nullable=empty) for name, kind, empty in COLUMNS),
        *(
            sa.CheckConstraint(f"{column} IN ({values})", name=op.f(f"ck_claim_{column}"))
            for column, values in ALLOWED.items()
        ),
        sa.CheckConstraint(
            "decided_by <> prepared_by AND second_by <> prepared_by AND second_by <> decided_by",
            name=op.f("ck_claim_other_people"),
        ),
        sa.CheckConstraint(
            "status NOT IN ('approved', 'refused', 'paid')"
            " OR (decided_by IS NOT NULL AND decided_at IS NOT NULL AND reason IS NOT NULL)",
            name=op.f("ck_claim_decided"),
        ),
        sa.CheckConstraint(
            "no_limit IS NULL OR status NOT IN ('approved', 'paid') OR second_by IS NOT NULL",
            name=op.f("ck_claim_owners_matter"),
        ),
        sa.CheckConstraint(
            "num_nonnulls(reason, proven_value, terms_of, prepared_by, goods, price)"
            " IN (0, 6)",
            name=op.f("ck_claim_prepared"),
        ),
        *_references(CLAIM, REFERENCES),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_claim")),
        sa.UniqueConstraint("parcel_id", name=op.f("uq_claim_parcel_id")),
    )
    op.create_index(op.f("ix_claim_created_at_id"), CLAIM, ["created_at", "id"])
    op.create_index(
        op.f("ix_claim_organisation_id_created_at_id"),
        CLAIM,
        ["organisation_id", "created_at", "id"],
    )
    op.create_index(
        "ix_claim_open", CLAIM, ["due_at", "id"], postgresql_where=sa.text(STILL_OPEN)
    )
    op.create_index(op.f("ix_claim_incident_id"), CLAIM, ["incident_id"])
    allow_insert_update(CLAIM)


def _create_note() -> None:
    op.create_table(
        NOTE,
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("claim_id", sa.Uuid(), nullable=False),
        sa.Column("step", sa.Text(), nullable=False),
        sa.Column("side", sa.Text(), nullable=True),
        sa.Column("by", sa.Uuid(), nullable=True),
        sa.Column("text", sa.Text(), nullable=True),
        sa.Column("created_at", MOMENT, nullable=False),
        sa.CheckConstraint(f"step IN ({STEPS})", name=op.f("ck_claim_note_step")),
        sa.CheckConstraint(f"side IN ({SIDES})", name=op.f("ck_claim_note_side")),
        *_references(NOTE, {"claim_id": "claim", "by": "user"}),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_claim_note")),
    )
    op.create_index(
        op.f("ix_claim_note_claim_id_created_at_id"), NOTE, ["claim_id", "created_at", "id"]
    )
    make_append_only(NOTE)


def _create_payment() -> None:
    op.create_table(
        PAYMENT,
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("claim_id", sa.Uuid(), nullable=False),
        sa.Column("part", sa.Text(), nullable=False),
        sa.Column("reference", sa.Text(), nullable=False),
        sa.Column("paid_at", MOMENT, nullable=False),
        sa.Column("paid_by", sa.Uuid(), nullable=True),
        sa.Column("created_at", MOMENT, nullable=False),
        sa.CheckConstraint("part IN ('goods', 'price')", name=op.f("ck_claim_payment_part")),
        *_references(PAYMENT, {"claim_id": "claim", "paid_by": "user"}),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_claim_payment")),
        sa.UniqueConstraint("claim_id", "part", name=op.f("uq_claim_payment_claim_id_part")),
        sa.UniqueConstraint("reference", name=op.f("uq_claim_payment_reference")),
    )
    make_append_only(PAYMENT)


def upgrade() -> None:
    _create_claim()
    _create_note()
    _create_payment()


def downgrade() -> None:
    for table in (PAYMENT, NOTE, CLAIM):
        op.drop_table(table)
