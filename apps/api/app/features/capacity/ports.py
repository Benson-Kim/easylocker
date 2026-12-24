from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Protocol
from uuid import UUID

from app.features.capacity.domain.hold import CapacityHold, Space
from easylocker_rules import ParcelSize


class Holds(Protocol):
    """Every method but active_of needs the location of the hold to be locked first."""

    def active_of(self, parcel_id: UUID) -> CapacityHold | None: ...

    def count_active(self, location_id: UUID, size_class: str, at: datetime) -> int:
        """Reservations past their time do not count, released or not."""

    def count_inside(self, location_id: UUID) -> int:
        """Everything not released, so also reservations that are on their way."""

    def expired_at(self, location_id: UUID, at: datetime) -> Sequence[CapacityHold]: ...

    def add(self, hold: CapacityHold) -> None:
        """Raises Conflict when the parcel already holds a place."""

    def save(self, hold: CapacityHold) -> None: ...


class HostedSpaces(Protocol):
    def lock(self, location_id: UUID) -> Space | None:
        """Holds the location until the transaction ends."""

    def close_if_drained(self, location_id: UUID, parcels_inside: int) -> bool: ...


class DrainableLocations(Protocol):
    def permit(self, location_id: UUID) -> None: ...

    def drain(self, location_id: UUID, version: int) -> None: ...


class ReservationTime(Protocol):
    def at(self, location_id: UUID, now: datetime) -> timedelta: ...


@dataclass(frozen=True)
class Arrival:
    """unexpected: no place was reserved. over_limit: the location now holds more than it
    agreed to. Neither stops an arrival, which is a fact. Both need a person's attention."""

    unexpected: bool
    over_limit: bool


class ParcelCapacity(Protocol):
    """What the parcel feature calls, in its own transaction. See DESIGN.md."""

    def reserve(self, parcel_id: UUID, location_id: UUID, size: ParcelSize) -> datetime:
        """Returns when the reservation ends. Asking again for the same place changes nothing.
        Raises Conflict with code location_not_accepting, parcel_does_not_fit, location_full or
        parcel_already_held, and NotFound for a location that does not exist."""

    def occupy(self, parcel_id: UUID, location_id: UUID) -> Arrival: ...

    def keep_as_evidence(self, parcel_id: UUID) -> None: ...

    def release(self, parcel_id: UUID) -> bool:
        """False when the parcel held no place. Safe to repeat."""

    def vacate(self, parcel_id: UUID) -> bool:
        """The parcel left the place it was in. A reservation at its destination stays, because
        a parcel that leaves a hub is still on its way there."""
