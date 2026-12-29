"""What a rider's phone told of a stop where nobody took the parcel

Revision ID: 0036
Revises: 0035
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

from app.shared.table_access import allow_insert_update

revision = "0036"
down_revision = "0035"
branch_labels = None
depends_on = None

MOMENT = sa.DateTime(timezone=True)
VISITS = "door_visit"
BELONGS_TO = (
    ("device_event_id", "device_event"),
    ("parcel_id", "parcel"),
    ("seller_organisation_id", "organisation"),
    ("rider_id", "user"),
    ("carrier_organisation_id", "organisation"),
    ("decided_by", "user"),
)
RULES = (
    (
        "reason",
        "reason IN ('NOT_FOUND', 'NOT_ANSWERING', 'REFUSED', 'UNSAFE', 'CLOSED',"
        " 'PAYMENT_NOT_ANSWERED', 'LEFT_EARLY')",
    ),
    ("tries", "tries IN ('USED', 'KEPT', 'SAME_VISIT', 'NOT_COUNTED', 'GIVEN_BACK')"),
    ("pay", "pay IN ('DUE', 'NOT_DUE', 'LOOK', 'WITH_ANOTHER')"),
    ("facts", "num_nonnulls(waited_ms, has_number) IN (0, 2)"),
    ("measures", "waited_ms >= 0 AND distance_m >= 0 AND accuracy_m >= 0"),
    ("decided", "num_nonnulls(decided_by, decided_at, decided_because) IN (0, 3)"),
    ("not_for_yourself", "decided_by <> rider_id"),
)
FOUND_BY = (
    ("created_at", "id"),
    ("pay", "created_at", "id"),
    ("parcel_id", "ended_at"),
    ("rider_id", "created_at", "id"),
    ("carrier_organisation_id", "created_at", "id"),
    ("seller_organisation_id", "created_at", "id"),
)


def upgrade() -> None:
    op.create_table(
        VISITS,
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("device_event_id", sa.Uuid(), nullable=False),
        sa.Column("parcel_id", sa.Uuid(), nullable=False),
        sa.Column("seller_organisation_id", sa.Uuid(), nullable=False),
        sa.Column("rider_id", sa.Uuid(), nullable=False),
        sa.Column("carrier_organisation_id", sa.Uuid(), nullable=False),
        sa.Column("visit_id", sa.Uuid(), nullable=True),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("left_because", sa.Text(), nullable=True),
        sa.Column("arrived_at", MOMENT, nullable=True),
        sa.Column("ended_at", MOMENT, nullable=False),
        sa.Column("waited_ms", sa.BigInteger(), nullable=True),
        sa.Column("has_number", sa.Boolean(), nullable=True),
        sa.Column("calls", postgresql.JSONB(), nullable=False),
        sa.Column("distance_m", sa.BigInteger(), nullable=True),
        sa.Column("accuracy_m", sa.BigInteger(), nullable=True),
        sa.Column("evidence", postgresql.JSONB(), nullable=False),
        sa.Column("tries", sa.Text(), nullable=False),
        sa.Column("pay", sa.Text(), nullable=False),
        sa.Column("missing", postgresql.ARRAY(sa.Text()), nullable=False),
        sa.Column("decided_by", sa.Uuid(), nullable=True),
        sa.Column("decided_at", MOMENT, nullable=True),
        sa.Column("decided_because", sa.Text(), nullable=True),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("created_at", MOMENT, nullable=False),
        sa.Column("updated_at", MOMENT, nullable=False),
        *(
            sa.CheckConstraint(rule, name=op.f(f"ck_{VISITS}_{name}"))
            for name, rule in RULES
        ),
        *(
            sa.ForeignKeyConstraint(
                [column], [f"{table}.id"], name=op.f(f"fk_{VISITS}_{column}_{table}")
            )
            for column, table in BELONGS_TO
        ),
        sa.PrimaryKeyConstraint("id", name=op.f(f"pk_{VISITS}")),
        sa.UniqueConstraint("device_event_id", name=op.f(f"uq_{VISITS}_device_event_id")),
    )
    for columns in FOUND_BY:
        op.create_index(op.f(f"ix_{VISITS}_{'_'.join(columns)}"), VISITS, list(columns))
    allow_insert_update(VISITS)


def downgrade() -> None:
    """What the phones told stays in device_event. Decisions of people are lost."""
    op.drop_table(VISITS)
