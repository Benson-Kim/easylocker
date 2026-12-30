"""Baseline: append-only guard and schema version visibility

Revision ID: 0001
Revises:
"""
from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE FUNCTION refuse_mutation() RETURNS trigger
        LANGUAGE plpgsql
        SET search_path = pg_catalog
        AS $$
        BEGIN
            RAISE EXCEPTION '% is append-only: % refused', TG_TABLE_NAME, TG_OP
                USING ERRCODE = 'restrict_violation';
        END;
        $$
        """
    )
    op.execute("GRANT SELECT ON alembic_version TO easylocker_app")


def downgrade() -> None:
    op.execute("REVOKE SELECT ON alembic_version FROM easylocker_app")
    op.execute("DROP FUNCTION refuse_mutation()")
