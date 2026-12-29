"""What buyers say is wrong, with their photos, until somebody has answered

<<<<<<<< HEAD:apps/api/migrations/versions/0045_what_buyers_report.py
Revision ID: 0045
Revises: 0044
========
Revision ID: 0046
Revises: 0045
>>>>>>>> origin/feat/buyer-access:apps/api/migrations/versions/0046_what_buyers_report.py
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

from app.shared.table_access import allow_delete, allow_insert_update, make_append_only

<<<<<<<< HEAD:apps/api/migrations/versions/0045_what_buyers_report.py
revision = "0045"
down_revision = "0044"
========
revision = "0046"
down_revision = "0045"
>>>>>>>> origin/feat/buyer-access:apps/api/migrations/versions/0046_what_buyers_report.py
branch_labels = None
depends_on = None

MOMENT = sa.DateTime(timezone=True)
KINDS = (
    "'coming', 'code_at_shop', 'code_for_door', 'code_replaced', 'pay_seller', 'last_day', "
    "'late', 'going_back', 'fee_returned', 'code_locked', 'payment_waits', "
    "'payment_wait_ended', 'payment_came', 'payment_not_found', 'payment_waived', "
    "'money_to_come_back', 'money_said_repaid', 'sealed', 'refused', 'put_back', 'place_out', "
    "'place_back', 'phone_check', 'more_time', 'not_sent', 'other_collector', "
    "'taken_by_another', 'code_for_pick_up', 'code_for_return', 'code_for_hand_on', "
    "'late_to_buyers', 'payment_asked', 'payment_reminder', 'money_to_pay_back', "
    "'place_lost', 'refused_by_buyer', 'do_not_send', 'sign_in_code', 'password_changed', "
    "'email_not_accepted', 'till_changed', 'phone_on_hold', 'terms_will_change', "
    "'emergency_admin', 'many_parcels', 'new_approver', 'way_in_searched', "
    "'many_phone_checks'"
)
KINDS_NOW = (
    "'coming', 'code_at_shop', 'code_for_door', 'code_replaced', 'pay_seller', 'last_day', "
    "'late', 'going_back', 'fee_returned', 'code_locked', 'payment_waits', "
    "'payment_wait_ended', 'payment_came', 'payment_not_found', 'payment_waived', "
    "'money_to_come_back', 'money_said_repaid', 'sealed', 'refused', 'put_back', 'place_out', "
    "'place_back', 'phone_check', 'more_time', 'not_sent', 'other_collector', "
    "'taken_by_another', 'report_taken', 'report_question', 'report_answered', "
    "'code_for_pick_up', 'code_for_return', 'code_for_hand_on', 'late_to_buyers', "
    "'payment_asked', 'payment_reminder', 'money_to_pay_back', 'place_lost', "
    "'refused_by_buyer', 'do_not_send', 'reported_by_buyer', 'sign_in_code', "
    "'password_changed', 'email_not_accepted', 'till_changed', 'phone_on_hold', "
    "'terms_will_change', 'emergency_admin', 'many_parcels', 'new_approver', "
    "'way_in_searched', 'many_phone_checks'"
)
TASKS = (
    "'not_holder', 'grant_reused', 'bad_grant', 'revoked_device', 'device_not_active', "
    "'wrong_device', 'after_terminal', 'wrong_state', 'bad_time', 'quarantined', "
    "'unconfirmed', 'contents_unknown', 'sequence_gap', 'missing_events', 'put_back', "
    "'collected_after_cancel', 'code_locked', 'standing_still', 'phone_on_hold', "
    "'left_with_parcels', 'rider_silent', 'released_in_fault', 'message_not_delivered', "
    "'not_found_at_shop', 'shop_problem', 'refusal_in_doubt'"
)
TASKS_NOW = (
    "'not_holder', 'grant_reused', 'bad_grant', 'revoked_device', 'device_not_active', "
    "'wrong_device', 'after_terminal', 'wrong_state', 'bad_time', 'quarantined', "
    "'unconfirmed', 'contents_unknown', 'sequence_gap', 'missing_events', 'put_back', "
    "'collected_after_cancel', 'code_locked', 'standing_still', 'phone_on_hold', "
    "'left_with_parcels', 'rider_silent', 'released_in_fault', 'message_not_delivered', "
    "'not_found_at_shop', 'shop_problem', 'refusal_in_doubt', 'buyer_report'"
)
<<<<<<<< HEAD:apps/api/migrations/versions/0045_what_buyers_report.py


========
>>>>>>>> origin/feat/buyer-access:apps/api/migrations/versions/0046_what_buyers_report.py
ONE_AT_A_TIME = (
    "'code_locked', 'standing_still', 'message_not_delivered', 'not_found_at_shop', "
    "'shop_problem', 'refusal_in_doubt'"
)
ONE_AT_A_TIME_NOW = f"{ONE_AT_A_TIME}, 'buyer_report'"


def _allow(table: str, kinds: str, *, is_checked: bool) -> None:
    name = op.f(f"ck_{table}_kind")
    op.drop_constraint(name, table, type_="check")
    op.create_check_constraint(name, table, f"kind IN ({kinds})", postgresql_not_valid=True)
    if is_checked:
        op.execute(f"ALTER TABLE {table} VALIDATE CONSTRAINT {name}")


def _one_task_at_a_time(kinds: str) -> None:
    op.drop_index("uq_custody_exception_one_task", table_name="custody_exception")
    op.create_index(
        "uq_custody_exception_one_task",
        "custody_exception",
        ["parcel_id", "kind"],
        unique=True,
        postgresql_where=sa.text(f"status <> 'resolved' AND kind IN ({kinds})"),
    )


def upgrade() -> None:
    op.create_table(
        "case",
        sa.Column("reference", sa.Text(), nullable=False),
        sa.Column("parcel_id", sa.Uuid(), nullable=False),
        sa.Column("kind", sa.Text(), nullable=False),
        sa.Column("trouble", sa.Text(), nullable=True),
        sa.Column("mpesa_number", sa.Text(), nullable=True),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column("proved_by", sa.Text(), nullable=False),
        sa.Column("visit_id", sa.Uuid(), nullable=False),
        sa.Column("seller_may_see", sa.Boolean(), nullable=False),
        sa.Column("entries", sa.Integer(), nullable=False),
        sa.Column("photos", sa.Integer(), nullable=False),
        sa.Column("due_at", MOMENT, nullable=True),
        sa.Column("waits_until", MOMENT, nullable=True),
        sa.Column("first_read_at", MOMENT, nullable=True),
        sa.Column("has_objected", sa.Boolean(), nullable=False),
        sa.Column("answered_by", postgresql.ARRAY(sa.Uuid()), nullable=False),
        sa.Column("closed_at", MOMENT, nullable=True),
        sa.Column("closed_because", sa.Text(), nullable=True),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("created_at", MOMENT, nullable=False),
        sa.Column("updated_at", MOMENT, nullable=False),
        sa.CheckConstraint(
            "kind IN ('not_received', 'wrong_or_empty', 'damaged', 'not_ordered', "
            "'cannot_collect', 'payment_query', 'other')",
            name=op.f("ck_case_kind"),
        ),
        sa.CheckConstraint(
            "trouble IN ('seller_says_no', 'seller_is_silent', 'wrong_till', 'asked_for_more')",
            name=op.f("ck_case_trouble"),
        ),
        sa.CheckConstraint(
            "status IN ('open', 'in_progress', 'waiting_on_customer', 'resolved', 'closed')",
            name=op.f("ck_case_status"),
        ),
        sa.CheckConstraint("proved_by IN ('digits', 'phone')", name=op.f("ck_case_proved_by")),
        sa.CheckConstraint(
            "closed_because IN ('settled', 'silent', 'another_number')",
            name=op.f("ck_case_closed_because"),
        ),
        sa.CheckConstraint(
            "(status IN ('open', 'in_progress')) = (due_at IS NOT NULL)"
            " AND (status IN ('waiting_on_customer', 'resolved')) = (waits_until IS NOT NULL)"
            " AND num_nonnulls(closed_at, closed_because)"
            " = CASE status WHEN 'closed' THEN 2 ELSE 0 END",
            name=op.f("ck_case_whose_turn"),
        ),
        sa.CheckConstraint(
            "(kind = 'payment_query') = (trouble IS NOT NULL)", name=op.f("ck_case_payment")
        ),
        sa.ForeignKeyConstraint(["parcel_id"], ["parcel.id"], name=op.f("fk_case_parcel_id_parcel")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_case")),
        sa.UniqueConstraint("reference", name=op.f("uq_case_reference")),
    )
    op.create_index(
        "uq_case_one_open_for_a_parcel",
        "case",
        ["parcel_id"],
        unique=True,
        postgresql_where=sa.text("status <> 'closed'"),
    )
    op.create_index(op.f("ix_case_parcel_id_created_at"), "case", ["parcel_id", "created_at"])
    op.create_index(op.f("ix_case_created_at_id"), "case", ["created_at", "id"])
    op.create_index(op.f("ix_case_status_created_at_id"), "case", ["status", "created_at", "id"])
    op.create_index(
        op.f("ix_case_waits_until"),
        "case",
        ["waits_until"],
        postgresql_where=sa.text("waits_until IS NOT NULL"),
    )
    allow_insert_update('"case"')
    op.create_table(
        "case_entry",
        sa.Column("case_id", sa.Uuid(), nullable=False),
        sa.Column("number", sa.Integer(), nullable=False),
        sa.Column("kind", sa.Text(), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("author_user_id", sa.Uuid(), nullable=True),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("created_at", MOMENT, nullable=False),
        sa.CheckConstraint(
            "kind IN ('opened', 'added', 'objected', 'settled', 'question', 'answer')",
            name=op.f("ck_case_entry_kind"),
        ),
        sa.CheckConstraint(
            "(kind IN ('question', 'answer')) = (author_user_id IS NOT NULL)",
            name=op.f("ck_case_entry_author"),
        ),
        sa.ForeignKeyConstraint(["case_id"], ["case.id"], name=op.f("fk_case_entry_case_id_case")),
        sa.ForeignKeyConstraint(
            ["author_user_id"], ["user.id"], name=op.f("fk_case_entry_author_user_id_user")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_case_entry")),
        sa.UniqueConstraint("case_id", "number", name=op.f("uq_case_entry_case_id_number")),
    )
    make_append_only("case_entry")
    op.create_table(
        "case_photo",
        sa.Column("parcel_id", sa.Uuid(), nullable=False),
        sa.Column("visit_id", sa.Uuid(), nullable=False),
        sa.Column("case_id", sa.Uuid(), nullable=True),
        sa.Column("entry_id", sa.Uuid(), nullable=True),
        sa.Column("media_type", sa.Text(), nullable=False),
        sa.Column("width", sa.Integer(), nullable=False),
        sa.Column("height", sa.Integer(), nullable=False),
        sa.Column("content", sa.LargeBinary(), nullable=True),
        sa.Column("gone_at", MOMENT, nullable=True),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("created_at", MOMENT, nullable=False),
        sa.Column("updated_at", MOMENT, nullable=False),
        sa.CheckConstraint(
            "media_type IN ('image/jpeg', 'image/png', 'image/webp')",
            name=op.f("ck_case_photo_media_type"),
        ),
        sa.CheckConstraint(
            "(case_id IS NULL) = (entry_id IS NULL)", name=op.f("ck_case_photo_belongs")
        ),
        sa.CheckConstraint(
            "(content IS NULL) = (gone_at IS NOT NULL)", name=op.f("ck_case_photo_gone")
        ),
        sa.ForeignKeyConstraint(
            ["parcel_id"], ["parcel.id"], name=op.f("fk_case_photo_parcel_id_parcel")
        ),
        sa.ForeignKeyConstraint(["case_id"], ["case.id"], name=op.f("fk_case_photo_case_id_case")),
        sa.ForeignKeyConstraint(
            ["entry_id"], ["case_entry.id"], name=op.f("fk_case_photo_entry_id_case_entry")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_case_photo")),
    )
    op.create_index(
        op.f("ix_case_photo_case_id"),
        "case_photo",
        ["case_id"],
        postgresql_where=sa.text("case_id IS NOT NULL"),
    )
    op.create_index(
        op.f("ix_case_photo_created_at"),
        "case_photo",
        ["created_at"],
        postgresql_where=sa.text("case_id IS NULL"),
    )
    allow_insert_update("case_photo")
    allow_delete("case_photo")
    _allow("message", KINDS_NOW, is_checked=True)
    _allow("custody_exception", TASKS_NOW, is_checked=True)
    _one_task_at_a_time(ONE_AT_A_TIME_NOW)


def downgrade() -> None:
    _one_task_at_a_time(ONE_AT_A_TIME)
    _allow("custody_exception", TASKS, is_checked=False)
    _allow("message", KINDS, is_checked=False)
    op.drop_table("case_photo")
    op.drop_table("case_entry")
    op.drop_table("case")
