from datetime import datetime, timedelta
from uuid import UUID

from app.features.locations.domain.bookable import BookableLocation
from app.features.locations.domain.location import Location
from app.features.locations.domain.schedule import Schedule
from app.features.locations.domain.values import DESTINATION_KINDS, zone_named
from app.shared.errors import NotFound


class NothingMissing:
    """A place whose contract, records and device are all in order."""

    def __init__(self, *unmet: str) -> None:
        self._unmet = frozenset(unmet)

    def unmet(self, location: Location, now: datetime) -> frozenset[str]:
        return self._unmet


class InMemoryLocationsForBooking:
    def __init__(self) -> None:
        self._places: dict[UUID, tuple[BookableLocation, Schedule]] = {}

    def put(self, place: BookableLocation, schedule: Schedule | None = None) -> None:
        self._places[place.id] = (place, schedule or Schedule())

    def find(self, location_id: UUID, at: datetime) -> BookableLocation | None:
        place, _ = self._places.get(location_id, (None, None))
        return place if place and place.kind in DESTINATION_KINDS else None

    def pickup_deadline(
        self, location_id: UUID, arrived_at: datetime, open_for: timedelta
    ) -> datetime:
        if location_id not in self._places:
            raise NotFound("Location not found.")
        place, schedule = self._places[location_id]
        return schedule.after_open_time(arrived_at, open_for, zone_named(place.timezone))
