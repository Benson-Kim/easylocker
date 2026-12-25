"""Two people approve taking a parcel into the platform's own custody

Revision ID: 0014
Revises: 0013
"""

from alembic import op

revision = "0014"
down_revision = "0013"
branch_labels = None
depends_on = None


def _allow(kinds: str) -> None:
    op.drop_constraint(op.f("ck_approval_kind"), "approval", type_="check")
    op.create_check_constraint(op.f("ck_approval_kind"), "approval", f"kind IN ({kinds})")


def upgrade() -> None:
    _allow("'extra_code', 'take_custody'")


def downgrade() -> None:
    op.execute("DELETE FROM approval WHERE kind = 'take_custody'")
    _allow("'extra_code'")
