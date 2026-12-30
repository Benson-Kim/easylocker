"""What people hold: a parcel, a seller's, those at a place, or all, and who ends it

Revision ID: 0062
Revises: 0061
"""

import sqlalchemy as sa
from alembic import op

from app.shared.table_access import allow_insert_update, make_append_only

revision = "0062"
down_revision = "0061"
branch_labels = None
depends_on = None

MOMENT = sa.DateTime(timezone=True)
HOLD, NOTE, TASKS, PARCEL = "hold", "hold_note", "custody_exception", "parcel"
ALLOWED = {
    "scope": "'parcel', 'seller', 'place', 'everything'",
    "grounds": "'drugs', 'weapon', 'stolen', 'fake', 'wildlife', 'fraud', 'danger',"
    " 'asked_by_authority', 'other'",
    "status": "'asked', 'placed', 'agreed', 'handed_over', 'declined', 'lifted', 'closed'",
    "way_out": "'lift', 'hand_over'",
    "paper": "'court_order', 'warrant', 'written_demand', 'none'",
}
STEPS = (
    "'placed', 'agreed', 'declined', 'reviewed', 'asked_to_lift', 'asked_to_hand_over',"
    " 'taken_back', 'lifted', 'handed_over', 'told'"
)
OPEN = "status IN ('asked', 'placed', 'agreed', 'handed_over')"
PEOPLE = ("placed_by", "agreed_by", "way_out_asked_by", "ended_by", "told_by")
STATES = (
    "'BOOKED', 'READY', 'IN_TRANSIT', 'AT_HUB', 'OUT_FOR_DELIVERY', 'AT_POINT', 'IN_LOCKER',"
    " 'DISPUTED', 'EXPIRED', 'RETURNING', 'IN_CUSTODY', 'DELIVERED', 'RETURNED', 'CANCELLED',"
    " 'LOST', 'DAMAGED', 'DISPOSED'"
)
ENDED = "'CANCELLED', 'DAMAGED', 'DELIVERED', 'DISPOSED', 'LOST', 'RETURNED'"
WHERE_IT_IS = {
    "ix_parcel_destination_location_id": ["destination_location_id"],
    "ix_parcel_holder_kind_holder_id": ["holder_kind", "holder_id"],
}
KINDS = (
    "'not_holder', 'grant_reused', 'bad_grant', 'revoked_device', 'device_not_active',"
    " 'wrong_device', 'after_terminal', 'wrong_state', 'bad_time', 'quarantined', 'unconfirmed',"
    " 'contents_unknown', 'sequence_gap', 'missing_events', 'put_back', 'collected_after_cancel',"
    " 'code_locked', 'standing_still', 'phone_on_hold', 'left_with_parcels', 'rider_silent',"
    " 'released_in_fault', 'message_not_delivered', 'not_found_at_shop', 'shop_problem',"
    " 'refusal_in_doubt'"
)
NEW_KIND = "'released_on_hold'"


def _allow(table: str, name: str, condition: str) -> None:
    op.drop_constraint(op.f(name), table, type_="check")
    op.create_check_constraint(op.f(name), table, condition)


def _index_what_has_not_ended(ended: str) -> None:
    for name, columns in WHERE_IT_IS.items():
        op.drop_index(op.f(name), PARCEL)
        op.create_index(
            op.f(name), PARCEL, columns, postgresql_where=sa.text(f"NOT (status IN ({ended}))")
        )


def _create_hold() -> None:
    op.create_table(
        HOLD,
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("scope", sa.Text(), nullable=False),
        sa.Column("subject_id", sa.Uuid(), nullable=True),
        sa.Column("grounds", sa.Text(), nullable=False),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column("placed_by", sa.Uuid(), nullable=False),
        sa.Column("in_force_since", MOMENT, nullable=True),
        sa.Column("agreed_by", sa.Uuid(), nullable=True),
        sa.Column("due_at", MOMENT, nullable=False),
        sa.Column("chased_for", MOMENT, nullable=True),
        sa.Column("way_out", sa.Text(), nullable=True),
        sa.Column("way_out_asked_by", sa.Uuid(), nullable=True),
        sa.Column("way_out_asked_at", MOMENT, nullable=True),
        sa.Column("may_tell", sa.Boolean(), nullable=True),
        sa.Column("officer_name", sa.Text(), nullable=True),
        sa.Column("officer_number", sa.Text(), nullable=True),
        sa.Column("station", sa.Text(), nullable=True),
        sa.Column("paper", sa.Text(), nullable=True),
        sa.Column("paper_number", sa.Text(), nullable=True),
        sa.Column("confirmed_by", sa.Text(), nullable=True),
        sa.Column("goods_list_reference", sa.Text(), nullable=True),
        sa.Column("taken_against_our_will", sa.Boolean(), nullable=True),
        sa.Column("ended_by", sa.Uuid(), nullable=True),
        sa.Column("ended_at", MOMENT, nullable=True),
        sa.Column("told_by", sa.Uuid(), nullable=True),
        sa.Column("settled_through", sa.Uuid(), nullable=True),
        sa.Column("settled_at", MOMENT, nullable=True),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("created_at", MOMENT, nullable=False),
        sa.Column("updated_at", MOMENT, nullable=False),
        *(
            sa.CheckConstraint(f"{column} IN ({values})", name=op.f(f"ck_hold_{column}"))
            for column, values in ALLOWED.items()
        ),
        sa.CheckConstraint(
            "(scope = 'everything') = (subject_id IS NULL)", name=op.f("ck_hold_subject")
        ),
        sa.CheckConstraint("agreed_by <> placed_by", name=op.f("ck_hold_two_people")),
        sa.CheckConstraint("ended_by <> way_out_asked_by", name=op.f("ck_hold_two_people_end_it")),
        sa.CheckConstraint(
            "num_nonnulls(way_out, way_out_asked_by, way_out_asked_at) IN (0, 3)",
            name=op.f("ck_hold_asked"),
        ),
        sa.CheckConstraint(
            "num_nonnulls(officer_name, officer_number, station, paper, goods_list_reference,"
            " taken_against_our_will) = CASE WHEN way_out = 'hand_over' THEN 6 ELSE 0 END",
            name=op.f("ck_hold_authority"),
        ),
        sa.CheckConstraint(
            "status IN ('asked', 'declined') OR in_force_since IS NOT NULL",
            name=op.f("ck_hold_in_force"),
        ),
        *(
            sa.ForeignKeyConstraint([column], ["user.id"], name=op.f(f"fk_hold_{column}_user"))
            for column in PEOPLE
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_hold")),
    )
    op.create_index(
        "uq_hold_open",
        HOLD,
        ["scope", sa.text("coalesce(subject_id, '00000000-0000-0000-0000-000000000000'::uuid)")],
        unique=True,
        postgresql_where=sa.text(OPEN),
    )
    op.create_index("ix_hold_due", HOLD, ["due_at", "id"], postgresql_where=sa.text(OPEN))
    op.create_index(
        "ix_hold_unsettled",
        HOLD,
        ["id"],
        postgresql_where=sa.text("status = 'lifted' AND settled_at IS NULL"),
    )
    op.create_index(op.f("ix_hold_created_at_id"), HOLD, ["created_at", "id"])
    op.create_index(op.f("ix_hold_subject_id"), HOLD, ["subject_id"])
    allow_insert_update(HOLD)


def _create_note() -> None:
    op.create_table(
        NOTE,
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("hold_id", sa.Uuid(), nullable=False),
        sa.Column("hold_version", sa.Integer(), nullable=False),
        sa.Column("step", sa.Text(), nullable=False),
        sa.Column("by", sa.Uuid(), nullable=False),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("created_at", MOMENT, nullable=False),
        sa.CheckConstraint(f"step IN ({STEPS})", name=op.f("ck_hold_note_step")),
        sa.ForeignKeyConstraint(["hold_id"], ["hold.id"], name=op.f("fk_hold_note_hold_id_hold")),
        sa.ForeignKeyConstraint(["by"], ["user.id"], name=op.f("fk_hold_note_by_user")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_hold_note")),
        sa.UniqueConstraint(
            "hold_id", "hold_version", name=op.f("uq_hold_note_hold_id_hold_version")
        ),
    )
    make_append_only(NOTE)


def upgrade() -> None:
    _create_hold()
    _create_note()
    _allow(PARCEL, "ck_parcel_status", f"status IN ({STATES}, 'SEIZED')")
    _index_what_has_not_ended(f"{ENDED}, 'SEIZED'")
    _allow(TASKS, "ck_custody_exception_kind", f"kind IN ({KINDS}, {NEW_KIND})")


def downgrade() -> None:
    op.execute(sa.text(f"DELETE FROM {TASKS} WHERE kind = {NEW_KIND}"))
    _allow(TASKS, "ck_custody_exception_kind", f"kind IN ({KINDS})")
    _index_what_has_not_ended(ENDED)
    _allow(PARCEL, "ck_parcel_status", f"status IN ({STATES})")
    op.drop_table(NOTE)
    op.drop_table(HOLD)
