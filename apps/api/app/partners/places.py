from collections.abc import Collection, Mapping
from datetime import datetime, timedelta
from typing import Literal
from uuid import UUID

from sqlalchemy.orm import Session

from app.features.capacity.commands import CapacityCommands
from app.features.capacity.wiring import capacity_commands
from app.features.custody.queries import is_arrival_in_doubt
from app.features.locations.queries import (
    DirectoryEntry,
    LocationKind,
    SqlLocationsForBooking,
    directory,
)
from app.features.locations.wiring import outages
from app.features.parcels.domain.facts import Arrival
from app.features.parcels.ports import LocationCard, OpeningHours, PlaceClosedError, PlaceOutage
from app.features.parcels.queries import hold_on
from app.features.settings.queries import (
    PICKUP_LOCKER_WINDOW_HOURS,
    PICKUP_MINIMUM_NOTICE_HOURS,
    PICKUP_MORE_TIME_HOURS,
    PICKUP_MORE_TIME_TIMES,
    PICKUP_STAFFED_WINDOW_HOURS,
    Placement,
    SqlSettingValues,
)
from app.shared.errors import Conflict, NotFound, Unavailable
from app.shared.uow import UnitOfWork
from easylocker_rules import Holder, ParcelSize

KINDS: dict[LocationKind, Literal["POINT", "LOCKER", "DESK", "HUB"]] = {
    LocationKind.POINT: "POINT",
    LocationKind.LOCKER: "LOCKER",
    LocationKind.DESK: "DESK",
    LocationKind.HUB: "HUB",
}


class HeldPlaces:
    def __init__(self, commands: CapacityCommands) -> None:
        self._commands = commands

    def reserve(self, parcel_id: str, location_id: str, size: ParcelSize) -> datetime | None:
        try:
            return self._commands.reserve(UUID(parcel_id), UUID(location_id), size)
        except Conflict as refused:
            if refused.code == "location_full":
                return None
            if refused.code == "location_not_accepting":
                raise PlaceClosedError from None
            raise

    def holds_place(self, parcel_id: str) -> bool:
        return self._commands.holds_place(UUID(parcel_id))

    def release(self, parcel_id: str) -> None:
        self._commands.release(UUID(parcel_id))


class OccupiedPlaces:
    """What a hand-off that already happened does to the places at locations. Nothing here says
    no to a full or closed location. It locks the location after the parcel."""

    def __init__(self, session: Session, commands: CapacityCommands, now: datetime) -> None:
        self._session = session
        self._commands = commands
        self._now = now

    def arrive(self, parcel_id: UUID, location_id: UUID, at: datetime) -> Arrival | None:
        try:
            taken = self._commands.occupy(parcel_id, location_id)
        except NotFound:
            return None
        except Conflict as moved:
            raise Unavailable from moved
        return Arrival(self._deadline(location_id, at), capacity_reserved=not taken.unexpected)

    def collected(
        self, parcel_id: UUID, going_to: UUID | None, size: ParcelSize, *, now_at: UUID | None
    ) -> None:
        self._commands.lock([place for place in (going_to, now_at) if place])
        try:
            if going_to:
                self._commands.keep_until_arrival(parcel_id, going_to, size)
        except NotFound:
            pass
        except Conflict as moved:
            raise Unavailable from moved
        if now_at:
            self.pass_through(parcel_id, now_at, still_expected=True)

    def pass_through(self, parcel_id: UUID, location_id: UUID, *, still_expected: bool) -> None:
        try:
            self._commands.pass_through(parcel_id, location_id, keep_reservation=still_expected)
        except NotFound:
            (self.leave if still_expected else self.give_up)(parcel_id)
        except Conflict as moved:
            raise Unavailable from moved

    def keep_as_evidence(self, parcel_id: UUID, location_id: UUID) -> None:
        self._commands.occupy(parcel_id, location_id)
        self._commands.keep_as_evidence(parcel_id)

    def leave(self, parcel_id: UUID) -> None:
        self._commands.vacate(parcel_id)

    def give_up(self, parcel_id: UUID) -> None:
        self._commands.release(parcel_id)

    def _deadline(self, location_id: UUID, at: datetime) -> datetime:
        """`at` rests on a device's clock and can be days old. The recipient hears of the parcel
        now, so they always have the shortest notice from now on."""
        (place,) = directory(self._session, [location_id], self._now)
        in_locker = place.kind is LocationKind.LOCKER
        window = PICKUP_LOCKER_WINDOW_HOURS if in_locker else PICKUP_STAFFED_WINDOW_HOURS
        found = SqlSettingValues(self._session).values(
            (window, PICKUP_MINIMUM_NOTICE_HOURS), self._now, Placement(location_id=location_id)
        )
        return max(
            self._after_open_hours(location_id, at, found[window.name]),
            self._after_open_hours(location_id, self._now, found[PICKUP_MINIMUM_NOTICE_HOURS.name]),
        )

    def _after_open_hours(self, location_id: UUID, start: datetime, hours: int) -> datetime:
        return after_open_hours(self._session, location_id, start, hours)


def after_open_hours(session: Session, location_id: UUID, start: datetime, hours: int) -> datetime:
    """A place without opening hours is not a reason to refuse what already happened, so its hours
    run around the clock."""
    window = timedelta(hours=hours)
    try:
        return SqlLocationsForBooking(session).pickup_deadline(location_id, start, window)
    except Conflict:
        return start + window


class MoreTimeAtPlaces:
    def __init__(self, uow: UnitOfWork) -> None:
        self._session = uow.session
        self._now = uow.context.now()
        self._capacity = capacity_commands(uow)
        self._values = SqlSettingValues(uow.session)

    def times(self) -> int:
        return self._values.value(PICKUP_MORE_TIME_TIMES, self._now)

    def last_day(self, location_id: UUID, start: datetime) -> datetime:
        placement = Placement(location_id=location_id)
        hours = self._values.value(PICKUP_MORE_TIME_HOURS, self._now, placement)
        return after_open_hours(self._session, location_id, start, hours)

    def has_room(self, location_id: UUID) -> bool:
        return self._capacity.has_room(location_id)

    def is_in_doubt(self, parcel_id: UUID) -> bool:
        """Somebody looks into its arrival, or people stopped it."""
        on_hold = hold_on(self._session, parcel_id) is not None
        return on_hold or is_arrival_in_doubt(self._session, parcel_id)


class OutagesOfPlaces:
    def __init__(self, session: Session) -> None:
        self._outages = outages(session)

    def is_owed(self, location_id: UUID) -> bool:
        return self._outages.is_owed(location_id)

    def take(self, outage_id: UUID) -> PlaceOutage | None:
        found = self._outages.take(outage_id)
        if found is None or found.ended_at is None:
            return None
        return PlaceOutage(found.started_at, found.ended_at, found.people_told)

    def settle(self, outage_id: UUID, now: datetime) -> None:
        self._outages.settle(outage_id, now)


class FaultsOfPlaces:
    def __init__(self, session: Session) -> None:
        self._outages = outages(session)

    def was_in_fault(self, holder: Holder, moment: datetime) -> bool:
        """A locker's compartments are not built yet, so only the place itself is asked."""
        if holder.kind != "LOCATION":
            return False
        return self._outages.was_in_fault(UUID(holder.id), moment)


class DirectoryOfPlaces:
    def __init__(self, session: Session, now: datetime) -> None:
        self._session = session
        self._now = now

    def cards(self, location_ids: Collection[str]) -> Mapping[str, LocationCard]:
        found = directory(self._session, [UUID(item) for item in location_ids], self._now)
        return {str(entry.id): _card(entry) for entry in found}


def _card(entry: DirectoryEntry) -> LocationCard:
    return LocationCard(
        id=str(entry.id),
        kind=KINDS[entry.kind],
        name=entry.name,
        area=entry.area,
        status=entry.status.upper(),
        accepts_parcels=entry.accepts_parcels,
        host_organisation_id=str(entry.organisation_id),
        opening_hours=tuple(
            OpeningHours(day.weekday, f"{day.hours.opens:%H:%M}", f"{day.hours.closes:%H:%M}")
            for day in entry.schedule.weekly
        ),
    )
