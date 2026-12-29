from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import BigInteger, CheckConstraint, ForeignKey, Index, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.features.visits.domain import Pay, Tries
from app.shared.database import Base, Identified, Updated, one_of
from app.shared.tenancy import Guarded
from app.shared.versioning import Versioned

REASONS = (
    "NOT_FOUND",
    "NOT_ANSWERING",
    "REFUSED",
    "UNSAFE",
    "CLOSED",
    "PAYMENT_NOT_ANSWERED",
    "LEFT_EARLY",
)


class DoorVisitRow(Identified, Versioned, Guarded, Updated, Base):
    """The exact position stays in the device's own signed event. Here is only how far it was."""

    __tablename__ = "door_visit"
    __table_args__ = (
        UniqueConstraint("device_event_id"),
        one_of("reason", *REASONS, name="reason"),
        one_of("tries", *(tries.value for tries in Tries), name="tries"),
        one_of("pay", *(pay.value for pay in Pay), name="pay"),
        CheckConstraint("num_nonnulls(waited_ms, has_number) IN (0, 2)", name="facts"),
        CheckConstraint("waited_ms >= 0 AND distance_m >= 0 AND accuracy_m >= 0", name="measures"),
        CheckConstraint(
            "num_nonnulls(decided_by, decided_at, decided_because) IN (0, 3)", name="decided"
        ),
        CheckConstraint("decided_by <> rider_id", name="not_for_yourself"),
        CheckConstraint(
            "(pay IN ('WITH_ANOTHER', 'WITH_STOP')) = (paid_with IS NOT NULL)", name="paid_with"
        ),
        Index(None, "created_at", "id"),
        Index(None, "pay", "created_at", "id"),
        Index(None, "parcel_id", "ended_at"),
        Index(None, "rider_id", "created_at", "id"),
        Index(None, "rider_id", "ended_at"),
        Index(None, "rider_id", "visit_id"),
        Index(None, "paid_with"),
        Index(None, "carrier_organisation_id", "created_at", "id"),
        Index(None, "seller_organisation_id", "created_at", "id"),
    )

    device_event_id: Mapped[UUID] = mapped_column(ForeignKey("device_event.id"))
    parcel_id: Mapped[UUID] = mapped_column(ForeignKey("parcel.id"))
    seller_organisation_id: Mapped[UUID] = mapped_column(ForeignKey("organisation.id"))
    rider_id: Mapped[UUID] = mapped_column(ForeignKey("user.id"))
    carrier_organisation_id: Mapped[UUID] = mapped_column(ForeignKey("organisation.id"))
    visit_id: Mapped[UUID | None]
    reason: Mapped[str] = mapped_column(Text)
    left_because: Mapped[str | None] = mapped_column(Text)
    arrived_at: Mapped[datetime | None]
    ended_at: Mapped[datetime]
    waited_ms: Mapped[int | None] = mapped_column(BigInteger)
    has_number: Mapped[bool | None]
    calls: Mapped[list[dict[str, Any]]] = mapped_column(JSONB)
    distance_m: Mapped[int | None] = mapped_column(BigInteger)
    accuracy_m: Mapped[int | None] = mapped_column(BigInteger)
    evidence: Mapped[list[dict[str, Any]]] = mapped_column(JSONB)
    tries: Mapped[str] = mapped_column(Text)
    pay: Mapped[str] = mapped_column(Text)
    paid_with: Mapped[UUID | None] = mapped_column(ForeignKey("door_visit.id"))
    missing: Mapped[list[str]] = mapped_column(ARRAY(Text))
    decided_by: Mapped[UUID | None] = mapped_column(ForeignKey("user.id"))
    decided_at: Mapped[datetime | None]
    decided_because: Mapped[str | None] = mapped_column(Text)
