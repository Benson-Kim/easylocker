from datetime import datetime
from uuid import UUID

from sqlalchemy import CheckConstraint, ForeignKey, Index, Text, text
from sqlalchemy.orm import Mapped, mapped_column

from app.features.number_changes.domain.change import OPEN, Because, ChangeStatus, Side
from app.shared.database import Base, Identified, Updated, one_of
from app.shared.tenancy import OrganisationOwned
from app.shared.versioning import Versioned

_OPEN = ", ".join(f"'{status.value}'" for status in ChangeStatus if status in OPEN)
STILL_OPEN = f"status IN ({_OPEN})"


class NumberChangeRow(Identified, Versioned, OrganisationOwned, Updated, Base):
    """Owned by the seller of the parcel. Both numbers and what was typed stay here and out of the
    audit trail."""

    __tablename__ = "recipient_phone_change"
    __table_args__ = (
        one_of("because", *(because.value for because in Because), name="because"),
        one_of("status", *(status.value for status in ChangeStatus), name="status"),
        one_of("objected_by", *(side.value for side in Side), name="objected_by"),
        CheckConstraint("from_phone <> to_phone AND (alone OR evidence <> '')", name="filled"),
        CheckConstraint(
            "num_nulls(first_person, second_person, started_at, takes_effect_at) IN (0, 4)"
            " AND (started_at IS NOT NULL OR status IN ('written', 'withdrawn', 'overtaken')"
            " OR (alone AND status = 'done'))",
            name="started",
        ),
        CheckConstraint(
            "started_at IS NULL OR (first_person <> second_person"
            " AND seller_agreed_at IS NOT NULL)",
            name="agreed",
        ),
        CheckConstraint(
            "(decided_by IS NULL) = (decided_at IS NULL)"
            " AND (decided_by IS NULL OR (objected_at IS NOT NULL"
            " AND decided_by NOT IN (first_person, second_person)))",
            name="third_person",
        ),
        CheckConstraint(
            f"(ended_at IS NULL) = ({STILL_OPEN})"
            " AND (status <> 'objected' OR objected_at IS NOT NULL)",
            name="ended",
        ),
        CheckConstraint("late_at IS NULL OR alone", name="late"),
        CheckConstraint("NOT alone OR by_seller", name="alone"),
        Index(
            "uq_recipient_phone_change_open",
            "parcel_id",
            unique=True,
            postgresql_where=text(STILL_OPEN),
        ),
        Index(None, "parcel_id", "created_at", "id"),
        Index(None, "written_by", "created_at"),
        Index(None, "to_phone", "created_at"),
    )

    parcel_id: Mapped[UUID] = mapped_column(ForeignKey("parcel.id"))
    organisation_id: Mapped[UUID] = mapped_column(
        "seller_organisation_id", ForeignKey("organisation.id")
    )
    from_phone: Mapped[str] = mapped_column(Text)
    to_phone: Mapped[str] = mapped_column(Text)
    because: Mapped[str] = mapped_column(Text)
    evidence: Mapped[str] = mapped_column(Text)
    written_by: Mapped[UUID] = mapped_column(ForeignKey("user.id"))
    by_seller: Mapped[bool]
    status: Mapped[str] = mapped_column(Text)
    seller_agreed_by: Mapped[UUID | None] = mapped_column(ForeignKey("user.id"))
    seller_agreed_at: Mapped[datetime | None]
    first_person: Mapped[UUID | None] = mapped_column(ForeignKey("user.id"))
    second_person: Mapped[UUID | None] = mapped_column(ForeignKey("user.id"))
    started_at: Mapped[datetime | None]
    takes_effect_at: Mapped[datetime | None]
    objected_by: Mapped[str | None] = mapped_column(Text)
    objected_at: Mapped[datetime | None]
    decided_by: Mapped[UUID | None] = mapped_column(ForeignKey("user.id"))
    decided_at: Mapped[datetime | None]
    note: Mapped[str | None] = mapped_column(Text)
    ended_at: Mapped[datetime | None]
    alone: Mapped[bool]
    late_at: Mapped[datetime | None]
