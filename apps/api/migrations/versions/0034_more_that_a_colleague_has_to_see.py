"""More that a colleague has to see: much looked at in a day, and somebody who can agree to things

Revision ID: 0034
Revises: 0033
"""

from alembic import op

revision = "0034"
down_revision = "0033"
branch_labels = None
depends_on = None

NOTICES = "staff_notice"
BEFORE = "'emergency_admin', 'first_colleague', 'many_parcels'"
AFTER = f"{BEFORE}, 'many_parcels_in_a_day', 'new_approver'"


def _allow(kinds: str) -> None:
    op.drop_constraint(op.f("ck_staff_notice_kind"), NOTICES, type_="check")
    op.create_check_constraint(op.f("ck_staff_notice_kind"), NOTICES, f"kind IN ({kinds})")


def upgrade() -> None:
    _allow(AFTER)


def downgrade() -> None:
    op.execute(
        "UPDATE staff_notice SET kind = 'many_parcels'"
        " WHERE kind IN ('many_parcels_in_a_day', 'new_approver')"
    )
    _allow(BEFORE)
