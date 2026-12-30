from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Protocol
from uuid import UUID

from app.features.capacity.domain.hold import CapacityHold, PassingParcel, Space
from easylocker_rules import ParcelSize


class Holds(Protocol):
    """Every method but active_of and passing_of needs the location to be locked first."""

    def active_of(self, parcel_id: UUID) -> CapacityHold | None: ...

    def passing_of(self, parcel_id: UUID) -> PassingParcel | None:
        """Where the parcel is, while it is at a location on its way through."""

    def count_active(self, location_id: UUID, size_class: str, at: datetime) -> int:
        """With the parcels on their way through. Reservations past their time do not count,
        released or not."""

    def count_inside(self, location_id: UUID) -> int:
        """Everything that is there, and the reservations of parcels still on their way."""

    def expired_at(self, location_id: UUID, at: datetime) -> Sequence[CapacityHold]: ...

    def add(self, hold: CapacityHold) -> None:
        """Raises Conflict when the parcel already holds a place."""

    def save(self, hold: CapacityHold) -> None: ...

    def add_passing(self, parcel: PassingParcel) -> None: ...

    def save_passing(self, parcel: PassingParcel) -> None: ...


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

    def keep_until_arrival(self, parcel_id: UUID, location_id: UUID, size: ParcelSize) -> bool:
        """A carrier has the parcel now, so its reservation no longer runs out. One that ran out
        before is taken again. False when there is no room for that: the seller is told, and the
        parcel travels on without a place."""

    def occupy(self, parcel_id: UUID, location_id: UUID) -> Arrival: ...

    def pass_through(
        self, parcel_id: UUID, location_id: UUID, *, keep_reservation: bool
    ) -> Arrival:
        """The parcel is at a location that is not its destination. It leaves the place it was
        in. keep_reservation is False when it no longer goes to its destination."""

    def keep_as_evidence(self, parcel_id: UUID) -> None: ...

    def release(self, parcel_id: UUID) -> bool:
        """False when the parcel held no place. Safe to repeat."""

    def vacate(self, parcel_id: UUID) -> bool:
        """The parcel left the place it was in, also one it only passed through. A reservation at
        its destination stays, because it is still on its way there."""
