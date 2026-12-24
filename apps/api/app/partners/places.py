from collections.abc import Collection, Mapping
from datetime import datetime
from typing import Literal, NoReturn
from uuid import UUID

from sqlalchemy.orm import Session

from app.features.capacity.commands import CapacityCommands
from app.features.locations.queries import DirectoryEntry, LocationKind, directory
from app.features.parcels.domain.record import ParcelRecord
from app.features.parcels.ports import LocationCard, OpeningHours, PlaceClosedError
from app.shared.errors import Conflict, Unavailable
from easylocker_rules import ParcelSize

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


class NoReturnRoutes:
    """Nobody plans or prices the way back yet. The routing unit replaces this."""

    def plan(self, record: ParcelRecord) -> NoReturn:
        raise Unavailable("Returns cannot be arranged here yet. Contact support.")
