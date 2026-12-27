from collections.abc import Iterable
from dataclasses import asdict
from datetime import date, datetime, time
from decimal import Decimal
from typing import Any
from uuid import UUID

from sqlalchemy import (
    CHAR,
    CheckConstraint,
    ForeignKey,
    Index,
    Numeric,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.features.locations.domain.activation import ActivationRequest, RequestStatus
from app.features.locations.domain.location import Location
from app.features.locations.domain.schedule import (
    DayException,
    Hours,
    Schedule,
    WeekdayHours,
)
from app.features.locations.domain.terms import AgreedTerms, NextTerms, PointTerms
from app.features.locations.domain.values import (
    Capabilities,
    LocationDetails,
    LocationKind,
    LocationStatus,
    Position,
)
from app.shared.areas import area_key
from app.shared.database import APPEND_ONLY, Base, Created, Identified, Updated, one_of
from app.shared.money import Money
from app.shared.tenancy import Guarded, OrganisationOwned
from app.shared.versioning import Versioned
from easylocker_rules import ParcelSize


class LocationRow(Identified, Versioned, OrganisationOwned, Updated, Base):
    """The three sides of the largest parcel are stored longest first, so that SQL can compare
    them with a parcel's sides in the same order."""

    __tablename__ = "location"
    __table_args__ = (
        one_of("kind", *(kind.value for kind in LocationKind), name="kind"),
        one_of("status", *(status.value for status in LocationStatus), name="status"),
        CheckConstraint(
            "latitude BETWEEN -90 AND 90 AND longitude BETWEEN -180 AND 180", name="position"
        ),
        CheckConstraint(
            "max_length_mm >= max_width_mm AND max_width_mm >= max_height_mm"
            " AND max_height_mm >= 1 AND max_weight_g >= 1",
            name="max_parcel",
        ),
        CheckConstraint("placement_end > placement_start", name="placement"),
        UniqueConstraint("organisation_id", "code"),
        Index(None, "organisation_id", "created_at", "id"),
        Index(None, "kind", "status", "area_key"),
        Index(None, "latitude", "longitude"),
    )

    organisation_id: Mapped[UUID] = mapped_column(ForeignKey("organisation.id"))
    kind: Mapped[str] = mapped_column(Text)
    code: Mapped[str] = mapped_column(Text)
    name: Mapped[str] = mapped_column(Text)
    address: Mapped[str] = mapped_column(Text)
    landmark: Mapped[str | None] = mapped_column(Text)
    area: Mapped[str] = mapped_column(Text)
    area_key: Mapped[str] = mapped_column(Text)
    latitude: Mapped[float]
    longitude: Mapped[float]
    plus_code: Mapped[str | None] = mapped_column(Text)
    timezone: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(Text)
    capabilities: Mapped[dict[str, Any]] = mapped_column(JSONB)
    max_length_mm: Mapped[int]
    max_width_mm: Mapped[int]
    max_height_mm: Mapped[int]
    max_weight_g: Mapped[int]
    contract_id: Mapped[UUID | None]
    placement_start: Mapped[date | None]
    placement_end: Mapped[date | None]
    last_contact_at: Mapped[datetime | None]
    schedule_version: Mapped[int]

    @property
    def position(self) -> Position:
        return Position(self.latitude, self.longitude)

    @property
    def max_parcel(self) -> ParcelSize:
        return ParcelSize(
            self.max_length_mm, self.max_width_mm, self.max_height_mm, self.max_weight_g
        )


class ActivationRequestRow(Identified, Versioned, OrganisationOwned, Updated, Base):
    """The reason is what a person typed, so it stays here and out of the audit trail."""

    __tablename__ = "location_activation_request"
    __table_args__ = (
        one_of("status", *(status.value for status in RequestStatus), name="status"),
        CheckConstraint("reason <> ''", name="reason"),
        CheckConstraint("jsonb_array_length(waived) > 0", name="waived"),
        CheckConstraint(
            "(status IN ('approved', 'declined')) = (decided_by IS NOT NULL)"
            " AND (decided_by IS NULL) = (decided_at IS NULL)",
            name="decided",
        ),
        CheckConstraint("status <> 'approved' OR decided_by <> requested_by", name="two_people"),
        Index(
            "uq_location_activation_request_open",
            "location_id",
            unique=True,
            postgresql_where=text("status = 'open'"),
        ),
        Index(None, "status", "created_at", "id"),
    )

    organisation_id: Mapped[UUID] = mapped_column(ForeignKey("organisation.id"))
    location_id: Mapped[UUID] = mapped_column(ForeignKey("location.id"))
    location_version: Mapped[int]
    waived: Mapped[list[str]] = mapped_column(JSONB)
    reason: Mapped[str] = mapped_column(Text)
    requested_by: Mapped[UUID] = mapped_column(ForeignKey("user.id"))
    status: Mapped[str] = mapped_column(Text)
    decided_by: Mapped[UUID | None] = mapped_column(ForeignKey("user.id"))
    decided_at: Mapped[datetime | None]


class OutageRow(Identified, Guarded, Base):
    """A time when nobody could rely on collecting there. time_returned_at is set once the parcels
    that waited there had it added to theirs."""

    __tablename__ = "location_outage"
    __table_args__ = (
        CheckConstraint("ended_at >= started_at", name="ended"),
        CheckConstraint("fault_until >= fault_from", name="fault"),
        CheckConstraint("time_returned_at IS NULL OR ended_at IS NOT NULL", name="returned"),
        Index(
            "uq_location_outage_open",
            "location_id",
            unique=True,
            postgresql_where=text("ended_at IS NULL"),
        ),
        Index(
            "ix_location_outage_owed",
            "location_id",
            postgresql_where=text("time_returned_at IS NULL"),
        ),
    )

    location_id: Mapped[UUID] = mapped_column(ForeignKey("location.id"))
    started_at: Mapped[datetime]
    ended_at: Mapped[datetime | None]
    people_told: Mapped[bool]
    time_returned_at: Mapped[datetime | None]
    fault_from: Mapped[datetime | None]
    fault_until: Mapped[datetime | None]


class OpeningHoursRow(Identified, Created, Base):
    """One schedule_version of a location is its whole week. Only the location's current version
    counts."""

    __tablename__ = "opening_hours"
    __table_args__ = (
        CheckConstraint("weekday BETWEEN 0 AND 6", name="weekday"),
        CheckConstraint("closes > opens OR closes = '00:00'", name="hours"),
        UniqueConstraint("location_id", "schedule_version", "weekday", "opens"),
        {"info": {APPEND_ONLY: True}},
    )

    location_id: Mapped[UUID] = mapped_column(ForeignKey("location.id"))
    schedule_version: Mapped[int]
    weekday: Mapped[int]
    opens: Mapped[time]
    closes: Mapped[time]


class OpeningExceptionRow(Identified, Created, Base):
    __tablename__ = "opening_exception"
    __table_args__ = (
        CheckConstraint(
            "closed = (opens IS NULL) AND closed = (closes IS NULL)", name="closed_or_hours"
        ),
        CheckConstraint("closes > opens OR closes = '00:00'", name="hours"),
        UniqueConstraint("location_id", "schedule_version", "on_date"),
        {"info": {APPEND_ONLY: True}},
    )

    location_id: Mapped[UUID] = mapped_column(ForeignKey("location.id"))
    schedule_version: Mapped[int]
    on_date: Mapped[date]
    closed: Mapped[bool]
    opens: Mapped[time | None]
    closes: Mapped[time | None]


class PointTermsRow(Identified, Versioned, Guarded, Updated, Base):
    __tablename__ = "point_terms"
    __table_args__ = (
        CheckConstraint("commission_per_parcel >= 0", name="commission"),
        CheckConstraint("max_parcels >= 1", name="max_parcels"),
        CheckConstraint("max_hold_days >= 1", name="max_hold_days"),
        CheckConstraint(
            "num_nulls(next_commission, next_max_parcels, next_max_hold_days, next_effective_from,"
            " next_proposed_by) IN (0, 5)",
            name="next_complete",
        ),
        CheckConstraint(
            "next_commission >= 0 AND next_max_parcels >= 1 AND next_max_hold_days >= 1",
            name="next_amounts",
        ),
        CheckConstraint("next_approved_by <> next_proposed_by", name="next_two_people"),
        Index(
            "ix_point_terms_next",
            "next_effective_from",
            postgresql_where=text("next_approved_by IS NOT NULL"),
        ),
        UniqueConstraint("location_id"),
    )

    location_id: Mapped[UUID] = mapped_column(ForeignKey("location.id"))
    commission_per_parcel: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    currency: Mapped[str] = mapped_column(CHAR(3))
    max_parcels: Mapped[int]
    max_hold_days: Mapped[int]
    effective_from: Mapped[date]
    next_commission: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    next_max_parcels: Mapped[int | None]
    next_max_hold_days: Mapped[int | None]
    next_effective_from: Mapped[date | None]
    next_proposed_by: Mapped[UUID | None] = mapped_column(ForeignKey("user.id"))
    next_approved_by: Mapped[UUID | None] = mapped_column(ForeignKey("user.id"))


def details_columns(details: LocationDetails) -> dict[str, Any]:
    height, width, length = details.max_parcel.sorted_sides()
    return {
        "name": details.name,
        "address": details.address,
        "landmark": details.landmark,
        "area": details.area,
        "area_key": area_key(details.area),
        "latitude": details.position.latitude,
        "longitude": details.position.longitude,
        "plus_code": details.plus_code,
        "timezone": details.timezone,
        "capabilities": asdict(details.capabilities),
        "max_length_mm": length,
        "max_width_mm": width,
        "max_height_mm": height,
        "max_weight_g": details.max_parcel.weight_g,
        "placement_start": details.placement_start,
        "placement_end": details.placement_end,
    }


def to_location(row: LocationRow) -> Location:
    return Location(
        id=row.id,
        organisation_id=row.organisation_id,
        kind=LocationKind(row.kind),
        code=row.code,
        details=LocationDetails(
            name=row.name,
            address=row.address,
            area=row.area,
            position=row.position,
            timezone=row.timezone,
            max_parcel=row.max_parcel,
            capabilities=Capabilities(**row.capabilities),
            landmark=row.landmark,
            plus_code=row.plus_code,
            placement_start=row.placement_start,
            placement_end=row.placement_end,
        ),
        status=LocationStatus(row.status),
        contract_id=row.contract_id,
        last_contact_at=row.last_contact_at,
        schedule_version=row.schedule_version,
        version=row.version,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


def to_request(row: ActivationRequestRow) -> ActivationRequest:
    return ActivationRequest(
        id=row.id,
        organisation_id=row.organisation_id,
        location_id=row.location_id,
        location_version=row.location_version,
        waived=tuple(row.waived),
        reason=row.reason,
        requested_by=row.requested_by,
        status=RequestStatus(row.status),
        decided_by=row.decided_by,
        decided_at=row.decided_at,
        version=row.version,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


def terms_columns(agreed: AgreedTerms) -> dict[str, Any]:
    return {
        "commission_per_parcel": agreed.commission.amount,
        "currency": agreed.commission.currency,
        "max_parcels": agreed.max_parcels,
        "max_hold_days": agreed.max_hold_days,
        "effective_from": agreed.effective_from,
    }


def next_columns(terms: PointTerms) -> dict[str, Any]:
    wanted = terms.next
    agreed = wanted.agreed if wanted else None
    return {
        "next_commission": agreed.commission.amount if agreed else None,
        "next_max_parcels": agreed.max_parcels if agreed else None,
        "next_max_hold_days": agreed.max_hold_days if agreed else None,
        "next_effective_from": agreed.effective_from if agreed else None,
        "next_proposed_by": wanted.proposed_by if wanted else None,
        "next_approved_by": wanted.approved_by if wanted else None,
    }


def _next(row: PointTermsRow) -> NextTerms | None:
    if (
        row.next_commission is None
        or row.next_max_parcels is None
        or row.next_max_hold_days is None
        or row.next_effective_from is None
        or row.next_proposed_by is None
    ):
        return None
    agreed = AgreedTerms(
        Money(row.next_commission, row.currency),
        row.next_max_parcels,
        row.next_max_hold_days,
        row.next_effective_from,
    )
    return NextTerms(agreed, row.next_proposed_by, row.next_approved_by)


def to_terms(row: PointTermsRow) -> PointTerms:
    return PointTerms(
        id=row.id,
        location_id=row.location_id,
        agreed=AgreedTerms(
            Money(row.commission_per_parcel, row.currency),
            row.max_parcels,
            row.max_hold_days,
            row.effective_from,
        ),
        version=row.version,
        created_at=row.created_at,
        updated_at=row.updated_at,
        next=_next(row),
    )


def to_schedule(
    weekly: Iterable[OpeningHoursRow], exceptions: Iterable[OpeningExceptionRow]
) -> Schedule:
    return Schedule(
        tuple(
            sorted(
                (WeekdayHours(row.weekday, Hours(row.opens, row.closes)) for row in weekly),
                key=lambda item: (item.weekday, item.hours),
            )
        ),
        tuple(
            sorted(
                (
                    DayException(
                        row.on_date,
                        Hours(row.opens, row.closes)
                        if row.opens is not None and row.closes is not None
                        else None,
                    )
                    for row in exceptions
                ),
                key=lambda item: item.on_date,
            )
        ),
    )
