from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    Index,
    LargeBinary,
    Text,
    UniqueConstraint,
    Uuid,
    text,
)
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, deferred, mapped_column

from app.features.cases.domain.case import (
    CaseKind,
    CaseStatus,
    ClosedBecause,
    EntryKind,
    ProvedBy,
    Trouble,
)
from app.shared.database import APPEND_ONLY, Base, Created, Identified, Updated, one_of
from app.shared.tenancy import Guarded
from app.shared.versioning import Versioned

NOT_CLOSED = "status <> 'closed'"


class CaseRow(Identified, Versioned, Guarded, Updated, Base):
    __tablename__ = "case"
    __table_args__ = (
        UniqueConstraint("reference"),
        one_of("kind", *(kind.value for kind in CaseKind), name="kind"),
        one_of("trouble", *(trouble.value for trouble in Trouble), name="trouble"),
        one_of("status", *(status.value for status in CaseStatus), name="status"),
        one_of("proved_by", *(way.value for way in ProvedBy), name="proved_by"),
        one_of("closed_because", *(why.value for why in ClosedBecause), name="closed_because"),
        CheckConstraint(
            "(status IN ('open', 'in_progress')) = (due_at IS NOT NULL)"
            " AND (status IN ('waiting_on_customer', 'resolved')) = (waits_until IS NOT NULL)"
            " AND num_nonnulls(closed_at, closed_because)"
            " = CASE status WHEN 'closed' THEN 2 ELSE 0 END",
            name="whose_turn",
        ),
        CheckConstraint("(kind = 'payment_query') = (trouble IS NOT NULL)", name="payment"),
        Index(
            "uq_case_one_open_for_a_parcel",
            "parcel_id",
            unique=True,
            postgresql_where=text(NOT_CLOSED),
        ),
        Index(None, "parcel_id", "created_at"),
        Index(None, "created_at", "id"),
        Index(None, "status", "created_at", "id"),
        Index(None, "waits_until", postgresql_where=text("waits_until IS NOT NULL")),
    )

    reference: Mapped[str] = mapped_column(Text)
    parcel_id: Mapped[UUID] = mapped_column(ForeignKey("parcel.id"))
    kind: Mapped[str] = mapped_column(Text)
    trouble: Mapped[str | None] = mapped_column(Text)
    mpesa_number: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(Text)
    proved_by: Mapped[str] = mapped_column(Text)
    visit_id: Mapped[UUID]
    seller_may_see: Mapped[bool]
    entries: Mapped[int]
    photos: Mapped[int]
    due_at: Mapped[datetime | None]
    waits_until: Mapped[datetime | None]
    first_read_at: Mapped[datetime | None]
    has_objected: Mapped[bool]
    answered_by: Mapped[list[UUID]] = mapped_column(ARRAY(Uuid))
    closed_at: Mapped[datetime | None]
    closed_because: Mapped[str | None] = mapped_column(Text)


NEWEST_FIRST = (CaseRow.closed_at.is_not(None), CaseRow.created_at.desc(), CaseRow.id)
"""One that is not closed is always the last one of its parcel."""


class CaseEntryRow(Identified, Created, Guarded, Base):
    __tablename__ = "case_entry"
    __table_args__ = (
        UniqueConstraint("case_id", "number"),
        one_of("kind", *(kind.value for kind in EntryKind), name="kind"),
        CheckConstraint(
            "(kind IN ('question', 'answer')) = (author_user_id IS NOT NULL)", name="author"
        ),
        {"info": {APPEND_ONLY: True}},
    )

    case_id: Mapped[UUID] = mapped_column(ForeignKey("case.id"))
    number: Mapped[int]
    kind: Mapped[str] = mapped_column(Text)
    body: Mapped[str] = mapped_column(Text)
    author_user_id: Mapped[UUID | None] = mapped_column(ForeignKey("user.id"))


class CasePhotoRow(Identified, Guarded, Updated, Base):
    """Sent before the report that names it. One that no report ever named is forgotten."""

    __tablename__ = "case_photo"
    __table_args__ = (
        one_of("media_type", "image/jpeg", "image/png", "image/webp", name="media_type"),
        CheckConstraint("(case_id IS NULL) = (entry_id IS NULL)", name="belongs"),
        CheckConstraint("(content IS NULL) = (gone_at IS NOT NULL)", name="gone"),
        Index(None, "case_id", postgresql_where=text("case_id IS NOT NULL")),
        Index(None, "created_at", postgresql_where=text("case_id IS NULL")),
    )

    parcel_id: Mapped[UUID] = mapped_column(ForeignKey("parcel.id"))
    visit_id: Mapped[UUID]
    case_id: Mapped[UUID | None] = mapped_column(ForeignKey("case.id"))
    entry_id: Mapped[UUID | None] = mapped_column(ForeignKey("case_entry.id"))
    media_type: Mapped[str] = mapped_column(Text)
    width: Mapped[int]
    height: Mapped[int]
    content: Mapped[bytes | None] = deferred(mapped_column(LargeBinary))
    gone_at: Mapped[datetime | None]
