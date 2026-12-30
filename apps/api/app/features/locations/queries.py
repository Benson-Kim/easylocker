from collections import defaultdict
from collections.abc import Collection, Sequence
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta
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

from app.features.compliance.queries import PaperKind, days_to_cover, subjects_with
from app.features.locations.domain.activation import RequestStatus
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
    ActivationRequestRow,
    LocationRow,
    OpeningExceptionRow,
    OpeningHoursRow,
    OutageRow,
    PointTermsRow,
    to_location,
    to_schedule,
    to_terms,
)
from app.shared.areas import area_key, same_town
from app.shared.errors import Conflict, NotFound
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
    "LocationStatus",
    "Near",
    "OfferableLocations",
    "Schedule",
    "SqlLocationsForBooking",
    "box_around",
    "directory",
    "hubs_for",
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


def offerable(now: datetime, wanted: LocationFilter, days: Collection[date]) -> OfferableLocations:
    """Reaches every organisation's locations: a seller may send a parcel to any of them. Show
    only what a seller may know about a location."""
    statement = (
        within(select(LocationRow), LocationRow, Scope.all_organisations())
        .join(PointTermsRow, PointTermsRow.location_id == LocationRow.id)
        .where(
            LocationRow.status == LocationStatus.ACTIVE.value,
            LocationRow.kind.in_([kind.value for kind in DESTINATION_KINDS]),
            LocationRow.id.in_(subjects_with(PaperKind.BUSINESS_PERMIT, days)),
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


@dataclass(frozen=True)
class ActivationRequestCard:
    """still_applies is False once the location changed, so that it cannot be approved."""

    id: UUID
    version: int
    location_id: UUID
    location_name: str
    waived: list[str]
    reason: str = field(repr=False)
    status: str
    still_applies: bool
    requested_by: UUID
    created_at: datetime
    decided_by: UUID | None
    decided_at: datetime | None


class ActivationRequestQueries:
    def __init__(self, session: Session, policy: LocationPolicy) -> None:
        self._session = session
        self._policy = policy

    def one(self, actor: Actor, request_id: UUID) -> ActivationRequestCard:
        found = self._visible(actor).where(ActivationRequestRow.id == request_id)
        row = self._session.scalars(found).one_or_none()
        if row is None:
            raise NotFound("Activation request not found.")
        return self._cards([row])[0]

    def page(
        self,
        actor: Actor,
        status: RequestStatus | None,
        location_id: UUID | None,
        request: PageRequest,
    ) -> Page[ActivationRequestCard]:
        statement = self._visible(actor)
        if status is not None:
            statement = statement.where(ActivationRequestRow.status == status.value)
        if location_id is not None:
            statement = statement.where(ActivationRequestRow.location_id == location_id)
        found = fetch_page(
            self._session,
            statement,
            request,
            created_at=ActivationRequestRow.created_at,
            row_id=ActivationRequestRow.id,
        )
        return Page(self._cards(found.items), found.next_cursor)

    def _visible(self, actor: Actor) -> Select[tuple[ActivationRequestRow]]:
        scope = self._policy.activate(actor)
        return within(select(ActivationRequestRow), ActivationRequestRow, scope).execution_options(
            populate_existing=True
        )

    def _cards(self, rows: Sequence[ActivationRequestRow]) -> list[ActivationRequestCard]:
        wanted = LocationRow.id.in_({row.location_id for row in rows})
        named = select(LocationRow.id, LocationRow.name, LocationRow.version)
        places = {
            found: (name, version)
            for found, name, version in self._session.execute(within(named, LocationRow, wanted))
        }
        return [_card(row, *places[row.location_id]) for row in rows]


def _card(row: ActivationRequestRow, name: str, version: int) -> ActivationRequestCard:
    return ActivationRequestCard(
        id=row.id,
        version=row.version,
        location_id=row.location_id,
        location_name=name,
        waived=row.waived,
        reason=row.reason,
        status=row.status,
        still_applies=row.status == RequestStatus.OPEN.value and row.location_version == version,
        requested_by=row.requested_by,
        created_at=row.created_at,
        decided_by=row.decided_by,
        decided_at=row.decided_at,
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
            accepts_parcels=location.accepts_new_parcels
            and handling is not None
            and may_take_in(self._session, location.id, at),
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
    landmark: str | None
    status: str
    organisation_id: UUID
    accepts_parcels: bool
    schedule: Schedule
    timezone: str


def is_within(session: Session, scope: Scope, location_id: UUID) -> bool:
    row = LocationRow
    statement = select(row.id).where(row.id == location_id)
    return session.scalars(within(statement, row, scope)).one_or_none() is not None


def map_place_of(session: Session, location_id: UUID) -> tuple[float, float] | None:
    """Latitude and longitude."""
    row = LocationRow
    statement = select(row.latitude, row.longitude).where(row.id == location_id)
    found = session.execute(within(statement, row, Scope.all_organisations())).first()
    return (found.latitude, found.longitude) if found else None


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
    permitted = with_a_permit(session, locations, at)
    return [
        DirectoryEntry(
            id=row.id,
            kind=LocationKind(row.kind),
            name=row.name,
            area=row.area,
            landmark=row.landmark,
            status=row.status,
            organisation_id=row.organisation_id,
            accepts_parcels=to_location(row).accepts_new_parcels
            and terms_id is not None
            and row.id in permitted,
            schedule=schedules[row.id],
            timezone=row.timezone,
        )
        for row, terms_id in rows
    ]


def host_of(session: Session, location_id: UUID) -> UUID | None:
    row = LocationRow
    found = select(row.organisation_id).where(row.id == location_id)
    host: UUID | None = session.scalar(within(found, row, Scope.all_organisations()))
    return host


def places_of(session: Session, organisations: Collection[UUID]) -> list[UUID]:
    """Every place that these organisations keep."""
    theirs = LocationRow.organisation_id.in_(organisations)
    return list(session.scalars(within(select(LocationRow.id), LocationRow, theirs)))


@dataclass(frozen=True)
class OpeningDay:
    """`is_unusual` when hours were set for this date alone, as for a holiday."""

    on: date
    hours: Sequence[tuple[time, time]]
    is_unusual: bool


def opening_days(entry: DirectoryEntry, at: datetime, count: int) -> list[OpeningDay]:
    """From today on, by the clock of the place."""
    today = at.astimezone(zone_named(entry.timezone)).date()
    unusual = {exception.on_date for exception in entry.schedule.exceptions}
    days = [today + timedelta(days=offset) for offset in range(count)]
    return [
        OpeningDay(
            day,
            [(hours.opens, hours.closes) for hours in entry.schedule.hours_on(day)],
            day in unusual,
        )
        for day in days
    ]


def was_open_for(entry: DirectoryEntry, since: datetime, long: timedelta, at: datetime) -> bool:
    """Whether the place was open for that long between the two moments, all in all."""
    if not entry.schedule.ever_opens:
        return False
    zone = zone_named(entry.timezone)
    try:
        return entry.schedule.after_open_time(since, long, zone) <= at
    except Conflict:
        return False


def out_since(session: Session, location_id: UUID) -> datetime | None:
    """Since when nobody can rely on collecting there. None while they can."""
    row = OutageRow
    goes_on = select(row.started_at).where(row.location_id == location_id, row.ended_at.is_(None))
    found: datetime | None = session.scalar(within(goes_on, row, Scope.all_organisations()))
    return found


def is_in_fault(session: Session, location_id: UUID) -> bool:
    row = LocationRow
    found = select(row.id).where(row.id == location_id, row.status == LocationStatus.FAULT.value)
    return session.scalar(within(found, row, Scope.all_organisations())) is not None


def with_a_permit(session: Session, locations: Collection[UUID], at: datetime) -> set[UUID]:
    """Those whose business permit covers the days a new parcel would be there."""
    permits = subjects_with(PaperKind.BUSINESS_PERMIT, days_to_cover(session, at))
    row = LocationRow
    found = select(row.id).where(row.id.in_(locations), row.id.in_(permits))
    return set(session.scalars(within(found, row, Scope.all_organisations())))


def may_take_in(session: Session, location_id: UUID, at: datetime) -> bool:
    return location_id in with_a_permit(session, [location_id], at)


def hubs_for(session: Session, areas: Collection[str], at: datetime) -> dict[str, UUID]:
    """The hub that serves each area, by area key: the oldest active one in the area, or else the
    oldest active one in the same town, of those with a business permit. An area without either is
    left out. The routing unit replaces this rule with one that knows distance and load."""
    towns = {area_key(area): same_town(area) for area in areas}
    statement = (
        within(
            select(LocationRow.area_key, LocationRow.created_at, LocationRow.id),
            LocationRow,
            Scope.all_organisations(),
        )
        .where(
            LocationRow.kind == LocationKind.HUB.value,
            LocationRow.status == LocationStatus.ACTIVE.value,
            LocationRow.area_key.in_({key for town in towns.values() for key in town}),
            LocationRow.id.in_(
                subjects_with(PaperKind.BUSINESS_PERMIT, days_to_cover(session, at))
            ),
        )
        .distinct(LocationRow.area_key)
        .order_by(LocationRow.area_key, LocationRow.created_at, LocationRow.id)
    )
    oldest = {key: (since, hub) for key, since, hub in session.execute(statement)}
    serving = {}
    for key, town in towns.items():
        nearby = [oldest[other] for other in town if other in oldest]
        if nearby:
            serving[key] = oldest.get(key, min(nearby))[1]
    return serving
