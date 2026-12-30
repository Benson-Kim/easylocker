from datetime import datetime
from uuid import UUID

from sqlalchemy import CheckConstraint, ForeignKey, Index, Text, UniqueConstraint, text
from sqlalchemy.orm import Mapped, mapped_column

from app.features.holds.domain.hold import (
    Grounds,
    HoldScope,
    HoldStatus,
    HoldStep,
    PaperShown,
    WayOut,
)
from app.shared.database import APPEND_ONLY, Base, Created, Identified, Updated, one_of
from app.shared.tenancy import Guarded
from app.shared.versioning import Versioned

STILL_OPEN = "status IN ('asked', 'placed', 'agreed', 'handed_over')"


class HoldRow(Identified, Versioned, Guarded, Updated, Base):
    """settled_at is when what it covered was given the time back that it cost. settled_through is
    how far that has come."""

    __tablename__ = "hold"
    __table_args__ = (
        one_of("scope", *(scope.value for scope in HoldScope), name="scope"),
        one_of("grounds", *(ground.value for ground in Grounds), name="grounds"),
        one_of("status", *(status.value for status in HoldStatus), name="status"),
        one_of("way_out", *(way.value for way in WayOut), name="way_out"),
        one_of("paper", *(paper.value for paper in PaperShown), name="paper"),
        CheckConstraint("(scope = 'everything') = (subject_id IS NULL)", name="subject"),
        CheckConstraint("agreed_by <> placed_by", name="two_people"),
        CheckConstraint("ended_by <> way_out_asked_by", name="two_people_end_it"),
        CheckConstraint(
            "num_nonnulls(way_out, way_out_asked_by, way_out_asked_at) IN (0, 3)", name="asked"
        ),
        CheckConstraint(
            "num_nonnulls(officer_name, officer_number, station, paper, goods_list_reference,"
            " taken_against_our_will) = CASE WHEN way_out = 'hand_over' THEN 6 ELSE 0 END",
            name="authority",
        ),
        CheckConstraint(
            "status IN ('asked', 'declined') OR in_force_since IS NOT NULL", name="in_force"
        ),
        Index(
            "uq_hold_open",
            "scope",
            text("coalesce(subject_id, '00000000-0000-0000-0000-000000000000'::uuid)"),
            unique=True,
            postgresql_where=text(STILL_OPEN),
        ),
        Index("ix_hold_due", "due_at", "id", postgresql_where=text(STILL_OPEN)),
        Index(
            "ix_hold_unsettled",
            "id",
            postgresql_where=text("status = 'lifted' AND settled_at IS NULL"),
        ),
        Index(None, "created_at", "id"),
        Index(None, "subject_id"),
    )

    scope: Mapped[str] = mapped_column(Text)
    subject_id: Mapped[UUID | None]
    grounds: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(Text)
    placed_by: Mapped[UUID] = mapped_column(ForeignKey("user.id"))
    in_force_since: Mapped[datetime | None]
    agreed_by: Mapped[UUID | None] = mapped_column(ForeignKey("user.id"))
    due_at: Mapped[datetime]
    chased_for: Mapped[datetime | None]
    way_out: Mapped[str | None] = mapped_column(Text)
    way_out_asked_by: Mapped[UUID | None] = mapped_column(ForeignKey("user.id"))
    way_out_asked_at: Mapped[datetime | None]
    may_tell: Mapped[bool | None]
    officer_name: Mapped[str | None] = mapped_column(Text)
    officer_number: Mapped[str | None] = mapped_column(Text)
    station: Mapped[str | None] = mapped_column(Text)
    paper: Mapped[str | None] = mapped_column(Text)
    paper_number: Mapped[str | None] = mapped_column(Text)
    confirmed_by: Mapped[str | None] = mapped_column(Text)
    goods_list_reference: Mapped[str | None] = mapped_column(Text)
    taken_against_our_will: Mapped[bool | None]
    ended_by: Mapped[UUID | None] = mapped_column(ForeignKey("user.id"))
    ended_at: Mapped[datetime | None]
    told_by: Mapped[UUID | None] = mapped_column(ForeignKey("user.id"))
    settled_through: Mapped[UUID | None]
    settled_at: Mapped[datetime | None]


class HoldNoteRow(Identified, Guarded, Created, Base):
    """Each step with what was typed about it. The audit trail has the step and not the text."""

    __tablename__ = "hold_note"
    __table_args__ = (
        one_of("step", *(step.value for step in HoldStep), name="step"),
        UniqueConstraint("hold_id", "hold_version"),
        {"info": {APPEND_ONLY: True}},
    )

    hold_id: Mapped[UUID] = mapped_column(ForeignKey("hold.id"))
    step: Mapped[str] = mapped_column(Text)
    hold_version: Mapped[int]
    by: Mapped[UUID] = mapped_column(ForeignKey("user.id"))
    text: Mapped[str] = mapped_column(Text)
