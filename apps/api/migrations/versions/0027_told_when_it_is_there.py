"""When a code was sent to its holder, and a shop's next terms, which two people agree to

Revision ID: 0027
Revises: 0026
"""

import sqlalchemy as sa
from alembic import op

revision = "0027"
down_revision = "0026"
branch_labels = None
depends_on = None

TERMS = "point_terms"
NEXT = (
    ("next_commission", sa.Numeric(12, 2)),
    ("next_max_parcels", sa.Integer()),
    ("next_max_hold_days", sa.Integer()),
    ("next_effective_from", sa.Date()),
    ("next_proposed_by", sa.Uuid()),
    ("next_approved_by", sa.Uuid()),
)
RULES = (
    (
        "next_complete",
        "num_nulls(next_commission, next_max_parcels, next_max_hold_days, next_effective_from,"
        " next_proposed_by) IN (0, 5)",
    ),
    ("next_amounts", "next_commission >= 0 AND next_max_parcels >= 1 AND next_max_hold_days >= 1"),
    ("next_two_people", "next_approved_by <> next_proposed_by"),
)


def upgrade() -> None:
    op.add_column(
        "access_grant", sa.Column("announced_at", sa.DateTime(timezone=True), nullable=True)
    )
    op.add_column("access_grant", sa.Column("bundle_id", sa.Uuid(), nullable=True))
    op.create_index(op.f("ix_access_grant_bundle_id"), "access_grant", ["bundle_id"])
    op.execute(sa.text("UPDATE access_grant SET announced_at = created_at"))
    for column, kind in NEXT:
        op.add_column(TERMS, sa.Column(column, kind, nullable=True))
    for column in ("next_proposed_by", "next_approved_by"):
        op.create_foreign_key(
            op.f(f"fk_point_terms_{column}_user"), TERMS, "user", [column], ["id"]
        )
    for name, rule in RULES:
        op.create_check_constraint(op.f(f"ck_point_terms_{name}"), TERMS, rule)
    op.create_index(
        "ix_point_terms_next",
        TERMS,
        ["next_effective_from"],
        postgresql_where=sa.text("next_approved_by IS NOT NULL"),
    )


def downgrade() -> None:
    """Terms that were agreed and have not started are forgotten. Propose them again later."""
    op.drop_index("ix_point_terms_next", table_name=TERMS)
    for name, _ in RULES:
        op.drop_constraint(op.f(f"ck_point_terms_{name}"), TERMS, type_="check")
    for column, _ in reversed(NEXT):
        op.drop_column(TERMS, column)
    op.drop_index(op.f("ix_access_grant_bundle_id"), table_name="access_grant")
    op.drop_column("access_grant", "bundle_id")
    op.drop_column("access_grant", "announced_at")
