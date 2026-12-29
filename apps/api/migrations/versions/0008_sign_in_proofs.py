"""Sign-in with two proofs, bounded code guesses, and tax numbers unique once checked

Revision ID: 0008
Revises: 0006
"""

import sqlalchemy as sa
from alembic import op

revision = "0008"
down_revision = "0007"
branch_labels = None
depends_on = None

UNIQUE_CLAIM = "uq_organisation_tax_id_blind_index_kind_legal_type_country"
TAX_COLUMNS = ["tax_id_blind_index", "kind", "legal_type", "country"]


def upgrade() -> None:
    op.drop_constraint(op.f("ck_session_method"), "session", type_="check")
    op.create_check_constraint(
        op.f("ck_session_method"), "session", "method IN ('password', 'code', 'password_and_code')"
    )
    op.create_index("ix_login_code_user_id_created_at", "login_code", ["user_id", "created_at"])
    op.drop_constraint(UNIQUE_CLAIM, "organisation", type_="unique")
    op.create_index("ix_organisation_tax_id_blind_index", "organisation", ["tax_id_blind_index"])
    op.create_index(
        "uq_organisation_checked_tax_id",
        "organisation",
        TAX_COLUMNS,
        unique=True,
        postgresql_where=sa.text("kyc_level > 0"),
    )
    op.execute(
        "UPDATE organisation SET kyc_level = 1 WHERE kind = 'seller' AND status = 'active'"
        " AND kyc_level = 0 AND tax_id_blind_index IS NOT NULL"
    )
    op.execute(
        "UPDATE \"user\" SET status = 'active', locked_until = NULL, failed_logins = 0"
        " WHERE status = 'locked'"
    )


def downgrade() -> None:
    op.drop_index("uq_organisation_checked_tax_id", "organisation")
    op.drop_index("ix_organisation_tax_id_blind_index", "organisation")
    op.create_unique_constraint(UNIQUE_CLAIM, "organisation", TAX_COLUMNS)
    op.drop_index("ix_login_code_user_id_created_at", "login_code")
    op.execute(
        "UPDATE session SET revoked_at = coalesce(revoked_at, now()), method = 'password'"
        " WHERE method = 'password_and_code'"
    )
    op.drop_constraint(op.f("ck_session_method"), "session", type_="check")
    op.create_check_constraint(
        op.f("ck_session_method"), "session", "method IN ('password', 'code')"
    )
