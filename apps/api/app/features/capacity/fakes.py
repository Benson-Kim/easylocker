from datetime import datetime, timedelta
from uuid import UUID

from app.features.capacity.domain.hold import COUNTED, CapacityHold, PassingParcel, Space
from app.features.capacity.ports import Arrival
from app.shared.clock import Clock
from app.shared.errors import Conflict, NotFound
from easylocker_rules import ParcelSize


class InMemoryCapacity:
    """ParcelCapacity for tests of other features. It refuses what the real one refuses."""

    def __init__(self, clock: Clock, reservation_time: timedelta = timedelta(hours=24)) -> None:
        self._clock = clock
        self._reservation_time = reservation_time
        self._spaces: dict[UUID, Space] = {}
        self._holds: dict[UUID, CapacityHold] = {}
        self._passing: dict[UUID, PassingParcel] = {}

    def put(self, location_id: UUID, space: Space) -> None:
        self._spaces[location_id] = space

    def reserve(self, parcel_id: UUID, location_id: UUID, size: ParcelSize) -> datetime:
        now = self._clock.now()
        space = self._space(location_id)
        current = self._holds.get(parcel_id)
        if current and not current.has_expired(now):
            if current.location_id != location_id or current.expires_at is None:
                raise Conflict("The parcel already has a place.", code="parcel_already_held")
            return current.expires_at
        self._holds.pop(parcel_id, None)
        space.admit(size, COUNTED, self._held(location_id, now))
        expires_at = now + self._reservation_time
        self._holds[parcel_id] = CapacityHold.reserve(
            parcel_id, location_id, COUNTED, expires_at=expires_at, now=now
        )
        return expires_at

    def keep_until_arrival(self, parcel_id: UUID, location_id: UUID, size: ParcelSize) -> bool:
        now, space = self._clock.now(), self._space(location_id)
        current = self._holds.get(parcel_id)
        if current is None or current.has_expired(now):
            self._holds.pop(parcel_id, None)
            try:
                space.admit(size, COUNTED, self._held(location_id, now), on_its_way=True)
            except Conflict:
                return False
            current = CapacityHold.reserve(
                parcel_id, location_id, COUNTED, expires_at=None, now=now
            )
            self._holds[parcel_id] = current
        current.keep_until_arrival(now)
        return True

    def occupy(self, parcel_id: UUID, location_id: UUID) -> Arrival:
        now = self._clock.now()
        space = self._space(location_id)
        current = self._holds.get(parcel_id)
        unexpected = current is None or current.location_id != location_id
        if current is None or unexpected:
            self._holds[parcel_id] = CapacityHold.arrive(parcel_id, location_id, COUNTED, now)
        else:
            current.occupy(now)
        self._passing.pop(parcel_id, None)
        return Arrival(unexpected, space.is_over(COUNTED, self._held(location_id, now)))

    def pass_through(
        self, parcel_id: UUID, location_id: UUID, *, keep_reservation: bool
    ) -> Arrival:
        now = self._clock.now()
        space = self._space(location_id)
        current = self._holds.get(parcel_id)
        if current and (current.is_there or not keep_reservation):
            del self._holds[parcel_id]
        self._passing[parcel_id] = PassingParcel.arrive(parcel_id, location_id, now)
        return Arrival(False, space.is_over(COUNTED, self._held(location_id, now)))

    def keep_as_evidence(self, parcel_id: UUID) -> None:
        if parcel_id not in self._holds:
            raise NotFound("The parcel holds no place.")
        self._holds[parcel_id].keep_as_evidence(self._clock.now())

    def release(self, parcel_id: UUID) -> bool:
        passing = self._passing.pop(parcel_id, None)
        return self._holds.pop(parcel_id, None) is not None or passing is not None

    def vacate(self, parcel_id: UUID) -> bool:
        hold = self._holds.get(parcel_id)
        if hold is not None and hold.is_there:
            return self.release(parcel_id)
        return self._passing.pop(parcel_id, None) is not None

    def _space(self, location_id: UUID) -> Space:
        if location_id not in self._spaces:
            raise NotFound("Location not found.")
        return self._spaces[location_id]

    def _held(self, location_id: UUID, now: datetime) -> int:
        return sum(
            hold.location_id == location_id and not hold.has_expired(now)
            for hold in self._holds.values()
        ) + sum(parcel.location_id == location_id for parcel in self._passing.values())
