import binascii
import json
from base64 import urlsafe_b64decode, urlsafe_b64encode
from dataclasses import dataclass
from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import ColumnElement, Select, func, literal, null, or_, select, tuple_, union_all
from sqlalchemy.orm import Session, aliased

from app.features.capacity.domain.hold import COUNTED, HoldKind
from app.features.capacity.policy import CapacityPolicy
from app.features.capacity.tables import CapacityHoldRow, PassingParcelRow
from app.features.compliance.queries import days_to_cover
from app.features.locations.queries import (
    BookableLocation,
    LocationFilter,
    LocationQueries,
    Near,
    OfferableLocations,
    Schedule,
    SqlLocationsForBooking,
    box_around,
    is_open_in,
    metres_from,
    offerable,
    schedules_of,
)
from app.shared.errors import NotFound, ValidationFailed
from app.shared.pagination import MAX_LIMIT, Page, PageRequest, fetch_page
from app.shared.request_context import Actor
from app.shared.tenancy import within


@dataclass(frozen=True)
class Occupancy:
    """version is the location's. max_parcels is None when it has no terms. occupied has the
    parcels that are on their way through as well."""

    location_id: UUID
    status: str
    version: int
    max_parcels: int | None
    reserved: int
    occupied: int
    evidence: int


@dataclass(frozen=True)
class Destination:
    """What a seller may know about a place. Nothing here says who hosts it, what the host is
    paid or how full it is."""

    id: UUID
    kind: str
    name: str
    area: str
    address: str
    landmark: str | None
    position: Any
    timezone: str
    capabilities: dict[str, Any]
    max_parcel: Any
    open_now: bool
    schedule: Schedule
    distance_m: int | None


@dataclass(frozen=True)
class DestinationPage:
    items: list[Destination]
    next_cursor: str | None


@dataclass(frozen=True)
class DistanceCursor:
    metres: int
    location_id: UUID

    def encode(self) -> str:
        raw = json.dumps([self.metres, str(self.location_id)])
        return urlsafe_b64encode(raw.encode()).decode().rstrip("=")

    @classmethod
    def decode(cls, value: str) -> "DistanceCursor":
        try:
            raw = urlsafe_b64decode(value + "=" * (-len(value) % 4))
            metres, location_id = json.loads(raw)
            if type(metres) is not int or not 0 <= metres < 2**31:
                raise ValueError
            return cls(metres, UUID(location_id))
        except (binascii.Error, ValueError, TypeError, AttributeError, RecursionError):
            raise ValidationFailed("This page link is not valid.", code="invalid_cursor") from None


def _with_room(found: OfferableLocations, now: datetime) -> Select[Any]:
    """Counts as reserve does. It takes no lock, so a place shown here can be gone by the time
    it is reserved."""
    at_location: ColumnElement[bool] = CapacityHoldRow.location_id == found.location.id
    passing_there: ColumnElement[bool] = PassingParcelRow.location_id == found.location.id
    held = (
        within(select(func.count()).select_from(CapacityHoldRow), CapacityHoldRow, at_location)
        .where(
            CapacityHoldRow.released_at.is_(None),
            or_(CapacityHoldRow.expires_at.is_(None), CapacityHoldRow.expires_at > now),
        )
        .correlate(found.location)
        .scalar_subquery()
    )
    passing = (
        within(select(func.count()).select_from(PassingParcelRow), PassingParcelRow, passing_there)
        .where(PassingParcelRow.left_at.is_(None))
        .correlate(found.location)
        .scalar_subquery()
    )
    statement = found.statement.where(held + passing < found.max_parcels)
    statement = within(statement, CapacityHoldRow, literal(True))
    return within(statement, PassingParcelRow, literal(True))


class DestinationQueries:
    def __init__(self, session: Session, policy: CapacityPolicy) -> None:
        self._session = session
        self._policy = policy

    def page(
        self,
        actor: Actor,
        wanted: LocationFilter,
        near: Near | None,
        request: PageRequest,
        now: datetime,
    ) -> DestinationPage:
        """Nearest first when a position is given, else the newest location first."""
        self._policy.choose_destination(actor)
        found = offerable(now, wanted, days_to_cover(self._session, now))
        statement = _with_room(found, now)
        if near is None:
            page = fetch_page(
                self._session,
                statement,
                request,
                created_at=found.location.created_at,
                row_id=found.location.id,
            )
            return self._shown([(row, None) for row in page.items], page.next_cursor, now)
        return self._nearest(found, statement, near, request, now)

    def _nearest(
        self,
        found: OfferableLocations,
        statement: Select[Any],
        near: Near,
        request: PageRequest,
        now: datetime,
    ) -> DestinationPage:
        metres, row_id = metres_from(near), found.location.id
        statement = statement.add_columns(metres).where(box_around(near), metres <= near.radius_m)
        if request.cursor is not None:
            after = DistanceCursor.decode(request.cursor)
            statement = statement.where(
                tuple_(metres, row_id) > tuple_(literal(after.metres), literal(after.location_id))
            )
        limit = max(1, min(request.limit, MAX_LIMIT))
        rows = self._session.execute(statement.order_by(metres, row_id).limit(limit + 1)).all()
        visible = [(row, distance) for row, distance in rows[:limit]]
        more = len(rows) > limit
        last = visible[-1] if visible else None
        cursor = DistanceCursor(last[1], last[0].id).encode() if more and last else None
        return self._shown(visible, cursor, now)

    def _shown(
        self, rows: list[tuple[Any, int | None]], cursor: str | None, now: datetime
    ) -> DestinationPage:
        schedules = schedules_of(self._session, [row.id for row, _ in rows])
        items = [
            Destination(
                id=row.id,
                kind=row.kind,
                name=row.name,
                area=row.area,
                address=row.address,
                landmark=row.landmark,
                position=row.position,
                timezone=row.timezone,
                capabilities={**row.capabilities, "inspection_allowed": True},
                max_parcel=row.max_parcel,
                open_now=is_open_in(schedules[row.id], row.timezone, now),
                schedule=schedules[row.id],
                distance_m=distance,
            )
            for row, distance in rows
        ]
        return DestinationPage(items, cursor)


class OpenDestinations:
    """For quotes: one destination, only when a parcel may be sent there now."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def find(self, location_id: UUID, now: datetime) -> BookableLocation | None:
        found = offerable(now, LocationFilter(), days_to_cover(self._session, now))
        statement = _with_room(found, now).where(found.location.id == location_id)
        if self._session.scalars(statement).one_or_none() is None:
            return None
        return SqlLocationsForBooking(self._session).find(location_id, now)


class CapacityQueries:
    def __init__(self, session: Session, locations: LocationQueries) -> None:
        self._session = session
        self._locations = locations

    def occupancy(self, actor: Actor, location_id: UUID) -> Occupancy:
        location = self._locations.one(actor, location_id)
        rows = self._session.execute(
            within(
                select(CapacityHoldRow.kind, func.count()),
                CapacityHoldRow,
                CapacityHoldRow.location_id == location.id,
            )
            .where(CapacityHoldRow.released_at.is_(None))
            .group_by(CapacityHoldRow.kind)
        )
        held = {kind: count for kind, count in rows}
        here: ColumnElement[bool] = PassingParcelRow.location_id == location.id
        passing = self._session.scalar(
            within(
                select(func.count()).select_from(PassingParcelRow), PassingParcelRow, here
            ).where(PassingParcelRow.left_at.is_(None))
        )
        return Occupancy(
            location_id=location.id,
            status=location.status,
            version=location.version,
            max_parcels=self._limit(actor, location_id),
            reserved=held.get(HoldKind.RESERVED.value, 0),
            occupied=held.get(HoldKind.OCCUPIED.value, 0) + (passing or 0),
            evidence=held.get(HoldKind.EVIDENCE.value, 0),
        )

    def holds(self, actor: Actor, location_id: UUID, request: PageRequest) -> Page[CapacityHoldRow]:
        location = self._locations.one(actor, location_id)
        inside = _everything_at(location.id)
        return fetch_page(
            self._session,
            select(inside),
            request,
            created_at=inside.created_at,
            row_id=inside.id,
        )

    def _limit(self, actor: Actor, location_id: UUID) -> int | None:
        try:
            return self._locations.terms(actor, location_id).agreed.max_parcels
        except NotFound:
            return None


def _everything_at(location_id: UUID) -> type[CapacityHoldRow]:
    """Places held and parcels on their way through as one list. The latter read as occupied."""
    at_location: ColumnElement[bool] = CapacityHoldRow.location_id == location_id
    held = within(select(CapacityHoldRow), CapacityHoldRow, at_location).where(
        CapacityHoldRow.released_at.is_(None)
    )
    said = {
        "kind": literal(HoldKind.OCCUPIED.value),
        "size_class": literal(COUNTED),
        "compartment_id": null(),
        "expires_at": null(),
        "released_at": null(),
    }
    columns = [
        said[column.key].label(column.key)
        if column.key in said
        else PassingParcelRow.__table__.c[column.key]
        for column in CapacityHoldRow.__table__.columns
    ]
    here: ColumnElement[bool] = PassingParcelRow.location_id == location_id
    passing = within(select(*columns), PassingParcelRow, here).where(
        PassingParcelRow.left_at.is_(None)
    )
    return aliased(CapacityHoldRow, union_all(held, passing).subquery())


def due_locations(session: Session, at: datetime, limit: int) -> list[UUID]:
    """Where reservations have run out, for the job that releases them."""
    due: ColumnElement[bool] = CapacityHoldRow.expires_at <= at
    statement = (
        within(select(CapacityHoldRow.location_id), CapacityHoldRow, due)
        .where(CapacityHoldRow.released_at.is_(None))
        .group_by(CapacityHoldRow.location_id)
        .order_by(func.min(CapacityHoldRow.expires_at))
        .limit(limit)
    )
    return list(session.scalars(statement))
