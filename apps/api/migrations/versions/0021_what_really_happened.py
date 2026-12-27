"""Two people can write down who really has a parcel, and every task of support has a last day

Revision ID: 0021
Revises: 0020
"""

import sqlalchemy as sa
from alembic import op

from app.shared.table_access import allow_insert_update

revision = "0021"
down_revision = "0020"
branch_labels = None
depends_on = None

MOMENT = sa.DateTime(timezone=True)
HOLDERS = "'SELLER', 'RIDER', 'LOCATION', 'COMPARTMENT', 'RECIPIENT', 'OPERATOR'"
KINDS = (
    "'not_holder', 'grant_reused', 'bad_grant', 'revoked_device', 'device_not_active',"
    " 'wrong_device', 'after_terminal', 'wrong_state', 'bad_time', 'quarantined', 'unconfirmed',"
    " 'contents_unknown', 'sequence_gap', 'missing_events'"
)
NEW_KINDS = "'put_back', 'collected_after_cancel', 'code_locked', 'standing_still'"
RULINGS = "'accepted', 'rejected', 'noted'"
NEW_RULINGS = "'resumed', 'sent_back', 'settled'"
APPROVALS = "'extra_code', 'take_custody'"
NEW_APPROVALS = "'accept_hand_over', 'correct_holder'"
CORRECTIVE = (
    "(kind = 'CORRECTIVE') = (resolver_user_id IS NOT NULL)"
    " AND (kind = 'CORRECTIVE') = (device_event_id IS NULL)"
    " AND (kind = 'CORRECTIVE') = "
)


def _replace(table: str, name: str, rule: str) -> None:
    constraint = op.f(f"ck_{table}_{name}")
    op.drop_constraint(constraint, table, type_="check")
    op.create_check_constraint(constraint, table, rule)


def upgrade() -> None:
    _create_corrections()
    op.add_column("custody_event", sa.Column("correction_id", sa.Uuid(), nullable=True))
    op.create_foreign_key(
        op.f("fk_custody_event_correction_id_custody_correction"),
        "custody_event",
        "custody_correction",
        ["correction_id"],
        ["id"],
    )
    _replace(
        "custody_event",
        "corrective",
        CORRECTIVE + "(cardinality(corrects) > 0 OR correction_id IS NOT NULL)",
    )
    op.add_column("custody_exception", sa.Column("due_at", MOMENT, nullable=True))
    _replace("custody_exception", "kind", f"kind IN ({KINDS}, {NEW_KINDS})")
    _replace("custody_exception", "ruling", f"ruling IN ({RULINGS}, {NEW_RULINGS})")
    _replace(
        "custody_exception",
        "resolved",
        "num_nonnulls(ruling, resolution, resolved_at)"
        " = CASE status WHEN 'resolved' THEN 3 ELSE 0 END"
        " AND (resolved_by IS NOT NULL) = (coalesce(ruling, 'settled') <> 'settled')",
    )
    op.create_index(
        "uq_custody_exception_one_task",
        "custody_exception",
        ["parcel_id", "kind"],
        unique=True,
        postgresql_where=sa.text(
            "status <> 'resolved' AND kind IN ('code_locked', 'standing_still')"
        ),
    )
    _replace("approval", "kind", f"kind IN ({APPROVALS}, {NEW_APPROVALS})")
    _keep_who_registered()


def _create_corrections() -> None:
    op.create_table(
        "custody_correction",
        sa.Column("parcel_id", sa.Uuid(), nullable=False),
        sa.Column("from_kind", sa.Text(), nullable=False),
        sa.Column("from_id", sa.Uuid(), nullable=False),
        sa.Column("to_kind", sa.Text(), nullable=False),
        sa.Column("to_id", sa.Uuid(), nullable=False),
        sa.Column("happened_at", MOMENT, nullable=False),
        sa.Column("evidence", sa.Text(), nullable=False),
        sa.Column("recipient_agrees", sa.Boolean(), nullable=False),
        sa.Column("written_by", sa.Uuid(), nullable=False),
        sa.Column("applied_at", MOMENT, nullable=True),
        sa.Column("applied_by", sa.Uuid(), nullable=True),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("updated_at", MOMENT, nullable=False),
        sa.Column("created_at", MOMENT, nullable=False),
        sa.CheckConstraint(
            f"from_kind IN ({HOLDERS})", name=op.f("ck_custody_correction_from_kind")
        ),
        sa.CheckConstraint(f"to_kind IN ({HOLDERS})", name=op.f("ck_custody_correction_to_kind")),
        sa.CheckConstraint("evidence <> ''", name=op.f("ck_custody_correction_evidence")),
        sa.CheckConstraint(
            "to_kind <> 'RECIPIENT' OR recipient_agrees",
            name=op.f("ck_custody_correction_recipient_agrees"),
        ),
        sa.CheckConstraint(
            "(applied_at IS NULL) = (applied_by IS NULL)",
            name=op.f("ck_custody_correction_applied"),
        ),
        sa.ForeignKeyConstraint(
            ["parcel_id"], ["parcel.id"], name=op.f("fk_custody_correction_parcel_id_parcel")
        ),
        *(
            sa.ForeignKeyConstraint(
                [column], ["user.id"], name=op.f(f"fk_custody_correction_{column}_user")
            )
            for column in ("written_by", "applied_by")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_custody_correction")),
    )
    op.create_index(op.f("ix_custody_correction_parcel_id"), "custody_correction", ["parcel_id"])
    allow_insert_update("custody_correction")


def _keep_who_registered() -> None:
    """Sellers that wait for approval already say so in the audit trail."""
    op.add_column("organisation", sa.Column("registered_by_id", sa.Uuid(), nullable=True))
    op.create_foreign_key(
        op.f("fk_organisation_registered_by_id_user"),
        "organisation",
        "user",
        ["registered_by_id"],
        ["id"],
    )
    op.execute(
        "UPDATE organisation SET registered_by_id = entry.actor_id FROM audit_entry AS entry"
        " WHERE entry.action = 'organisation.registered' AND entry.actor_kind = 'person'"
        " AND entry.subject_kind = 'organisation' AND entry.subject_id = organisation.id"
        ' AND EXISTS (SELECT 1 FROM "user" WHERE "user".id = entry.actor_id)'
    )


def downgrade() -> None:
    op.drop_column("organisation", "registered_by_id")
    op.execute(f"DELETE FROM approval WHERE kind IN ({NEW_APPROVALS})")
    _replace("approval", "kind", f"kind IN ({APPROVALS})")
    op.drop_index("uq_custody_exception_one_task", table_name="custody_exception")
    op.execute(
        f"DELETE FROM custody_exception WHERE kind IN ({NEW_KINDS}) OR ruling IN ({NEW_RULINGS})"
    )
    _replace(
        "custody_exception",
        "resolved",
        "num_nonnulls(ruling, resolution, resolved_by, resolved_at)"
        " = CASE status WHEN 'resolved' THEN 4 ELSE 0 END",
    )
    _replace("custody_exception", "ruling", f"ruling IN ({RULINGS})")
    _replace("custody_exception", "kind", f"kind IN ({KINDS})")
    op.drop_column("custody_exception", "due_at")
    _drop_correction_rule()
    op.drop_column("custody_event", "correction_id")
    op.drop_table("custody_correction")


def _drop_correction_rule() -> None:
    """The chain is never edited, so entries that name a correction stay as they are. The older
    rule holds for new ones only."""
    constraint = op.f("ck_custody_event_corrective")
    op.drop_constraint(constraint, "custody_event", type_="check")
    op.create_check_constraint(
        constraint,
        "custody_event",
        CORRECTIVE + "(cardinality(corrects) > 0)",
        postgresql_not_valid=True,
    )
