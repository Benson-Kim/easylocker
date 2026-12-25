from datetime import datetime
from uuid import UUID

from sqlalchemy import CheckConstraint, ForeignKey, Index, Text, text
from sqlalchemy.orm import Mapped, mapped_column

from app.features.capacity.domain.hold import CapacityHold, HoldKind, PassingParcel
from app.shared.database import Base, Identified, Updated, one_of
from app.shared.tenancy import Guarded

HELD = text("released_at IS NULL")
STILL = text("left_at IS NULL")


class CapacityHoldRow(Identified, Guarded, Updated, Base):
    """The seller and the host both have a part in a hold, so no single organisation owns it."""

    __tablename__ = "capacity_hold"
    __table_args__ = (
        one_of("kind", *(kind.value for kind in HoldKind), name="kind"),
        CheckConstraint(
            "(kind = 'reserved') = (expires_at IS NOT NULL)", name="only_reservations_expire"
        ),
        Index(
            "uq_capacity_hold_compartment_id", "compartment_id", unique=True, postgresql_where=HELD
        ),
        Index("uq_capacity_hold_parcel_id", "parcel_id", unique=True, postgresql_where=HELD),
        Index(None, "location_id", "created_at", "id", postgresql_where=HELD),
        Index(None, "expires_at", postgresql_where=HELD),
    )

    parcel_id: Mapped[UUID] = mapped_column(ForeignKey("parcel.id"))
    location_id: Mapped[UUID] = mapped_column(ForeignKey("location.id"))
    compartment_id: Mapped[UUID | None]
    kind: Mapped[str] = mapped_column(Text)
    size_class: Mapped[str] = mapped_column(Text)
    expires_at: Mapped[datetime | None]
    released_at: Mapped[datetime | None]


class PassingParcelRow(Identified, Guarded, Updated, Base):
    """A parcel that is at a location on its way through, until left_at. It has a table of its own
    because the same parcel also has a place reserved where it is going."""

    __tablename__ = "passing_parcel"
    __table_args__ = (
        Index("uq_passing_parcel_parcel_id", "parcel_id", unique=True, postgresql_where=STILL),
        Index(None, "location_id", "created_at", "id", postgresql_where=STILL),
    )

    parcel_id: Mapped[UUID] = mapped_column(ForeignKey("parcel.id"))
    location_id: Mapped[UUID] = mapped_column(ForeignKey("location.id"))
    left_at: Mapped[datetime | None]


def to_passing(row: PassingParcelRow) -> PassingParcel:
    return PassingParcel(
        id=row.id,
        parcel_id=row.parcel_id,
        location_id=row.location_id,
        left_at=row.left_at,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


def to_hold(row: CapacityHoldRow) -> CapacityHold:
    return CapacityHold(
        id=row.id,
        parcel_id=row.parcel_id,
        location_id=row.location_id,
        kind=HoldKind(row.kind),
        size_class=row.size_class,
        expires_at=row.expires_at,
        released_at=row.released_at,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )
