from collections import defaultdict
from collections.abc import Collection
from dataclasses import dataclass
from datetime import datetime, timedelta
from math import cos, radians
from typing import Any, TypeVar
from uuid import UUID

from sqlalchemy import (
    Date,
    DateTime,
    Integer,
    Select,
    SQLColumnExpression,
    Time,
    and_,
    cast,
    exists,
    extract,
    func,
    literal,
    or_,
    select,
)
from sqlalchemy.orm import Session

from app.features.locations.domain.bookable import BookableLocation, HandlingTerms
from app.features.locations.domain.schedule import MIDNIGHT, Schedule
from app.features.locations.domain.terms import PointTerms
from app.features.locations.domain.values import (
    DESTINATION_KINDS,
    LocationKind,
    LocationStatus,
    zone_named,
)
from app.features.locations.policy import LocationPolicy
from app.features.locations.tables import (
    LocationRow,
    OpeningExceptionRow,
    OpeningHoursRow,
    PointTermsRow,
    to_location,
    to_schedule,
    to_terms,
)
from app.shared.areas import area_key
from app.shared.errors import NotFound
from app.shared.pagination import Page, PageRequest, fetch_page
from app.shared.request_context import Actor
from app.shared.scope import Scope
from app.shared.tenancy import within
from easylocker_rules import ParcelSize

__all__ = [
    "BookableLocation",
    "DirectoryEntry",
    "HandlingTerms",
    "LocationFilter",
    "LocationKind",
    "LocationQueries",
    "Near",
    "OfferableLocations",
    "Schedule",
    "SqlLocationsForBooking",
    "box_around",
    "directory",
    "hub_for",
    "is_open_in",
    "metres_from",
    "offerable",
    "schedules_of",
]


Row = TypeVar("Row", OpeningHoursRow, OpeningExceptionRow)

EARTH_RADIUS_M = 6_371_000
METRES_PER_DEGREE = 111_000


@dataclass(frozen=True)
class LocationFilter:
    kind: LocationKind | None = None
    status: LocationStatus | None = None
    area: str | None = None
    fits: ParcelSize | None = None
    open_now: bool = False


@dataclass(frozen=True)
class LocationSchedule:
    version: int
    schedule: Schedule


def _local(now: datetime) -> SQLColumnExpression[datetime]:
    moment = literal(now, DateTime(timezone=True))
    return func.timezone(LocationRow.timezone, moment, type_=DateTime())


def _open_at(now: datetime) -> SQLColumnExpression[bool]:
    """The same rule as Schedule.is_open: an exception replaces the whole day."""
    local = _local(now)
    today, clock = cast(local, Date), cast(local, Time)
    weekday = cast(extract("isodow", local), Integer) - 1

    def spans(row: type[OpeningHoursRow] | type[OpeningExceptionRow]) -> Any:
        return and_(row.opens <= clock, or_(row.closes > clock, row.closes == MIDNIGHT))

    excepted = and_(
        OpeningExceptionRow.location_id == LocationRow.id,
        OpeningExceptionRow.schedule_version == LocationRow.schedule_version,
        OpeningExceptionRow.on_date == today,
    )
    usual = and_(
        OpeningHoursRow.location_id == LocationRow.id,
        OpeningHoursRow.schedule_version == LocationRow.schedule_version,
        OpeningHoursRow.weekday == weekday,
    )
    return or_(
        exists().where(excepted, spans(OpeningExceptionRow)),
        and_(~exists().where(excepted), exists().where(usual, spans(OpeningHoursRow))),
    )


def _matching(statement: Select[Any], wanted: LocationFilter, now: datetime) -> Select[Any]:
    if wanted.kind is not None:
        statement = statement.where(LocationRow.kind == wanted.kind.value)
    if wanted.status is not None:
        statement = statement.where(LocationRow.status == wanted.status.value)
    if wanted.area is not None:
        statement = statement.where(LocationRow.area_key == area_key(wanted.area))
    if wanted.fits is not None:
        shortest, middle, longest = wanted.fits.sorted_sides()
        statement = statement.where(
            LocationRow.max_length_mm >= longest,
            LocationRow.max_width_mm >= middle,
            LocationRow.max_height_mm >= shortest,
            LocationRow.max_weight_g >= wanted.fits.weight_g,
        )
    if wanted.open_now:
        statement = statement.where(_open_at(now))
    return statement


@dataclass(frozen=True)
class OfferableLocations:
    """Active destinations whose terms are in force. max_parcels bounds what they may hold; the
    capacity feature leaves out the full ones."""

    statement: Select[tuple[LocationRow]]
    location: type[LocationRow]
    max_parcels: SQLColumnExpression[int]


def offerable(now: datetime, wanted: LocationFilter) -> OfferableLocations:
    """Reaches every organisation's locations: a seller may send a parcel to any of them. Show
    only what a seller may know about a location."""
    statement = (
        within(select(LocationRow), LocationRow, Scope.all_organisations())
        .join(PointTermsRow, PointTermsRow.location_id == LocationRow.id)
        .where(
            LocationRow.status == LocationStatus.ACTIVE.value,
            LocationRow.kind.in_([kind.value for kind in DESTINATION_KINDS]),
            PointTermsRow.effective_from <= cast(_local(now), Date),
        )
    )
    statement = within(statement, PointTermsRow, PointTermsRow.location_id == LocationRow.id)
    return OfferableLocations(
        _matching(statement, wanted, now), LocationRow, PointTermsRow.max_parcels
    )


def _current(row: type[Row], locations: Collection[UUID]) -> Select[tuple[Row]]:
    joined = and_(
        row.location_id == LocationRow.id, row.schedule_version == LocationRow.schedule_version
    )
    statement = select(row).join(LocationRow, joined).where(row.location_id.in_(locations))
    return within(statement, LocationRow, Scope.all_organisations())


def schedules_of(session: Session, locations: Collection[UUID]) -> dict[UUID, Schedule]:
    """Two queries, however many locations are asked for. Hours are public."""
    weekly: dict[UUID, list[OpeningHoursRow]] = defaultdict(list)
    exceptions: dict[UUID, list[OpeningExceptionRow]] = defaultdict(list)
    for hours in session.scalars(_current(OpeningHoursRow, locations)):
        weekly[hours.location_id].append(hours)
    for exception in session.scalars(_current(OpeningExceptionRow, locations)):
        exceptions[exception.location_id].append(exception)
    return {found: to_schedule(weekly[found], exceptions[found]) for found in locations}


def is_open_in(schedule: Schedule, timezone: str, at: datetime) -> bool:
    return schedule.is_open(at, zone_named(timezone))


@dataclass(frozen=True)
class Near:
    """radius_m is at most a few hundred kilometres. Places across the date line are missed."""

    latitude: float
    longitude: float
    radius_m: int


def metres_from(near: Near) -> SQLColumnExpression[int]:
    """The great-circle distance, in whole metres so that a page can end at an exact value."""
    here, there = func.radians(near.latitude), func.radians(LocationRow.latitude)
    across = func.radians(LocationRow.longitude - near.longitude)
    half = func.power(func.sin((there - here) / 2), 2) + func.cos(here) * func.cos(
        there
    ) * func.power(func.sin(across / 2), 2)
    return cast(2 * EARTH_RADIUS_M * func.asin(func.least(1, func.sqrt(half))), Integer)


def box_around(near: Near) -> SQLColumnExpression[bool]:
    """A cheap first cut the position index can serve."""
    tall = near.radius_m / METRES_PER_DEGREE
    wide = tall / max(cos(radians(near.latitude)), 0.01)
    return and_(
        LocationRow.latitude.between(near.latitude - tall, near.latitude + tall),
        LocationRow.longitude.between(near.longitude - wide, near.longitude + wide),
    )


class LocationQueries:
    def __init__(self, session: Session, policy: LocationPolicy) -> None:
        self._session = session
        self._policy = policy

    def one(self, actor: Actor, location_id: UUID) -> LocationRow:
        return self._row(self._policy.read(actor), location_id)

    def page(
        self, actor: Actor, wanted: LocationFilter, request: PageRequest, now: datetime
    ) -> Page[LocationRow]:
        visible = within(select(LocationRow), LocationRow, self._policy.read(actor))
        return fetch_page(
            self._session,
            _matching(visible, wanted, now),
            request,
            created_at=LocationRow.created_at,
            row_id=LocationRow.id,
        )

    def schedule(self, actor: Actor, location_id: UUID) -> LocationSchedule:
        row = self.one(actor, location_id)
        return LocationSchedule(row.version, schedules_of(self._session, [row.id])[row.id])

    def terms(self, actor: Actor, location_id: UUID) -> PointTerms:
        found = _terms_of(self._session, self.one(actor, location_id).id)
        if found is None:
            raise NotFound("This location has no terms yet.")
        return found

    def _row(self, scope: Scope, location_id: UUID) -> LocationRow:
        statement = within(
            select(LocationRow).where(LocationRow.id == location_id), LocationRow, scope
        ).execution_options(populate_existing=True)
        row: LocationRow | None = self._session.scalars(statement).one_or_none()
        if row is None:
            raise NotFound("Location not found.")
        return row


def _terms_of(session: Session, location_id: UUID) -> PointTerms | None:
    statement = within(
        select(PointTermsRow), PointTermsRow, PointTermsRow.location_id == location_id
    )
    row = session.scalars(statement.execution_options(populate_existing=True)).one_or_none()
    return to_terms(row) if row else None


class SqlLocationsForBooking:
    def __init__(self, session: Session) -> None:
        self._session = session

    def find(self, location_id: UUID, at: datetime) -> BookableLocation | None:
        row = self._row(location_id)
        if row is None or row.kind not in {kind.value for kind in DESTINATION_KINDS}:
            return None
        location = to_location(row)
        terms = _terms_of(self._session, location_id)
        today = at.astimezone(zone_named(row.timezone)).date()
        handling = (
            HandlingTerms(
                terms.id, terms.version, terms.agreed.commission, terms.agreed.max_hold_days
            )
            if terms and terms.in_force(today)
            else None
        )
        return BookableLocation(
            id=location.id,
            organisation_id=location.organisation_id,
            kind=location.kind,
            name=location.details.name,
            area=location.details.area,
            timezone=location.details.timezone,
            max_parcel=location.details.max_parcel,
            accepts_parcels=location.accepts_new_parcels and handling is not None,
            terms=handling,
        )

    def pickup_deadline(
        self, location_id: UUID, arrived_at: datetime, open_for: timedelta
    ) -> datetime:
        row = self._row(location_id)
        if row is None:
            raise NotFound("Location not found.")
        schedule = schedules_of(self._session, [location_id])[location_id]
        return schedule.after_open_time(arrived_at, open_for, zone_named(row.timezone))

    def _row(self, location_id: UUID) -> LocationRow | None:
        statement = within(
            select(LocationRow).where(LocationRow.id == location_id),
            LocationRow,
            Scope.all_organisations(),
        )
        return self._session.scalars(statement).one_or_none()


@dataclass(frozen=True)
class DirectoryEntry:
    """What a parcel's seller may know about any place the parcel passes."""

    id: UUID
    kind: LocationKind
    name: str
    area: str
    status: str
    organisation_id: UUID
    accepts_parcels: bool
    schedule: Schedule


def directory(session: Session, locations: Collection[UUID], at: datetime) -> list[DirectoryEntry]:
    """Three queries, however many locations are asked for. Unknown ids are left out. Free space
    is not looked at."""
    if not locations:
        return []
    in_force = and_(
        PointTermsRow.location_id == LocationRow.id,
        PointTermsRow.effective_from <= cast(_local(at), Date),
    )
    known = LocationRow.id.in_(locations)
    statement = within(
        within(
            select(LocationRow, PointTermsRow.id).outerjoin(PointTermsRow, in_force).where(known),
            LocationRow,
            Scope.all_organisations(),
        ),
        PointTermsRow,
        known,
    )
    rows = session.execute(statement).all()
    schedules = schedules_of(session, [row.id for row, _ in rows])
    return [
        DirectoryEntry(
            id=row.id,
            kind=LocationKind(row.kind),
            name=row.name,
            area=row.area,
            status=row.status,
            organisation_id=row.organisation_id,
            accepts_parcels=to_location(row).accepts_new_parcels and terms_id is not None,
            schedule=schedules[row.id],
        )
        for row, terms_id in rows
    ]


def hub_for(session: Session, area: str) -> UUID | None:
    """The oldest active hub in the area, or the oldest active hub anywhere when the area has
    none. The routing unit replaces this rule with one that knows distance and load."""
    elsewhere = LocationRow.area_key != area_key(area)
    statement = (
        within(select(LocationRow.id), LocationRow, Scope.all_organisations())
        .where(
            LocationRow.kind == LocationKind.HUB.value,
            LocationRow.status == LocationStatus.ACTIVE.value,
        )
        .order_by(elsewhere, LocationRow.created_at, LocationRow.id)
        .limit(1)
    )
    found: UUID | None = session.scalar(statement)
    return found
