from collections.abc import Collection
from dataclasses import dataclass
from datetime import datetime
from typing import Any
from uuid import UUID

from app.features.capacity.domain.hold import COUNTED, CapacityHold, PassingParcel, Space
from app.features.capacity.events import RESERVATION_EXPIRED
from app.features.capacity.ports import (
    Arrival,
    DrainableLocations,
    Holds,
    HostedSpaces,
    ReservationTime,
)
from app.shared.errors import Conflict, NotFound
from app.shared.ports import AuditRecord, AuditTrail, Outbox, Subject
from app.shared.request_context import RequestContext
from easylocker_rules import ParcelSize

__all__ = ["Arrival", "CapacityCommands", "DrainLocation", "DrainLocations"]


class CapacityCommands:
    """Takes and gives back places. Each command locks the location before it counts or changes
    its holds, and locks two locations in the order of their ids."""

    def __init__(
        self,
        context: RequestContext,
        holds: Holds,
        spaces: HostedSpaces,
        reservation_time: ReservationTime,
        audit: AuditTrail,
        outbox: Outbox,
    ) -> None:
        self._context = context
        self._holds = holds
        self._spaces = spaces
        self._reservation_time = reservation_time
        self._audit = audit
        self._outbox = outbox

    def reserve(self, parcel_id: UUID, location_id: UUID, size: ParcelSize) -> datetime:
        now = self._context.now()
        space, current = self._lock(parcel_id, location_id)
        if current and current.has_expired(now):
            self._release(current, "capacity.expired", now)
            current = None
        if current:
            return self._repeated(current, location_id)
        held = self._holds.count_active(location_id, COUNTED, now)
        space.admit(size, COUNTED, held)
        expires_at = now + self._reservation_time.at(location_id, now)
        hold = CapacityHold.reserve(parcel_id, location_id, COUNTED, expires_at=expires_at, now=now)
        self._holds.add(hold)
        self._record("capacity.reserved", hold)
        return expires_at

    def keep_until_arrival(self, parcel_id: UUID, location_id: UUID, size: ParcelSize) -> bool:
        now = self._context.now()
        space, current = self._lock(parcel_id, location_id)
        if current and (current.has_expired(now) or current.location_id != location_id):
            self._release(current, "capacity.expired", now)
            current = None
        if current is None:
            held = self._holds.count_active(location_id, COUNTED, now)
            try:
                space.admit(size, COUNTED, held, on_its_way=True)
            except Conflict:
                self._announce_lost(parcel_id, location_id)
                return False
            current = CapacityHold.reserve(
                parcel_id, location_id, COUNTED, expires_at=None, now=now
            )
            self._holds.add(current)
        else:
            current.keep_until_arrival(now)
            self._holds.save(current)
        self._record("capacity.kept_until_arrival", current)
        return True

    def lock(self, location_ids: Collection[UUID]) -> None:
        """For a caller that is about to change several locations in one transaction."""
        for location_id in sorted(location_ids):
            self._spaces.lock(location_id)

    def occupy(self, parcel_id: UUID, location_id: UUID) -> Arrival:
        now = self._context.now()
        space, current = self._lock(parcel_id, location_id)
        unexpected = current is None or current.location_id != location_id
        if current and not unexpected:
            hold = current
            hold.occupy(now)
            self._holds.save(hold)
        else:
            if current:
                self._release(current, "capacity.released", now)
            hold = CapacityHold.arrive(parcel_id, location_id, COUNTED, now)
            self._holds.add(hold)
        self._leave_passing(parcel_id, now)
        arrival = self._arrival(space, location_id, unexpected=unexpected, now=now)
        self._record(
            "capacity.occupied",
            hold,
            unexpected=arrival.unexpected,
            over_limit=arrival.over_limit,
        )
        return arrival

    def pass_through(
        self, parcel_id: UUID, location_id: UUID, *, keep_reservation: bool
    ) -> Arrival:
        now = self._context.now()
        space, current = self._lock(parcel_id, location_id)
        earlier = self._holds.passing_of(parcel_id)
        if earlier is None or earlier.location_id != location_id:
            self._leave_passing(parcel_id, now)
            passing = PassingParcel.arrive(parcel_id, location_id, now)
            self._holds.add_passing(passing)
        else:
            passing = earlier
        if current and (current.is_there or not keep_reservation):
            self._release(current, "capacity.released", now)
        arrival = self._arrival(space, location_id, unexpected=False, now=now)
        self._record_passing("capacity.passing", passing, over_limit=arrival.over_limit)
        return arrival

    def keep_as_evidence(self, parcel_id: UUID) -> None:
        hold = self._locked_hold(parcel_id)
        if hold is None:
            raise NotFound("The parcel holds no place.")
        hold.keep_as_evidence(self._context.now())
        self._holds.save(hold)
        self._record("capacity.kept_as_evidence", hold)

    def release(self, parcel_id: UUID) -> bool:
        hold = self._locked_hold(parcel_id)
        left = self._leave_passing(parcel_id, self._context.now())
        if hold is None:
            return left
        self._release(hold, "capacity.released", self._context.now())
        return True

    def vacate(self, parcel_id: UUID) -> bool:
        hold = self._locked_hold(parcel_id)
        left = self._leave_passing(parcel_id, self._context.now())
        if hold is None or not hold.is_there:
            return left
        self._release(hold, "capacity.released", self._context.now())
        return True

    def expire_at(self, location_id: UUID) -> int:
        """Releases the reservations of one location whose time is over."""
        self._spaces.lock(location_id)
        now = self._context.now()
        expired = self._holds.expired_at(location_id, now)
        for hold in expired:
            self._release(hold, "capacity.expired", now)
            self._announce_lost(hold.parcel_id, location_id)
        return len(expired)

    def has_room(self, location_id: UUID) -> bool:
        """For one more parcel than it keeps or expects. A place that is full or over its limit
        needs its shelf for those that are on their way."""
        space = self._spaces.lock(location_id)
        if space is None or COUNTED not in space.limits:
            return False
        held = self._holds.count_active(location_id, COUNTED, self._context.now())
        return held < space.limits[COUNTED]

    def holds_place(self, parcel_id: UUID) -> bool:
        current = self._holds.active_of(parcel_id)
        return current is not None and not current.has_expired(self._context.now())

    def _announce_lost(self, parcel_id: UUID, location_id: UUID) -> None:
        self._outbox.enqueue(
            RESERVATION_EXPIRED,
            {"location_id": str(location_id)},
            subject=Subject("parcel", parcel_id),
        )

    def _repeated(self, current: CapacityHold, location_id: UUID) -> datetime:
        if current.location_id != location_id or current.expires_at is None:
            raise Conflict("The parcel already has a place.", code="parcel_already_held")
        return current.expires_at

    def _arrival(
        self, space: Space, location_id: UUID, *, unexpected: bool, now: datetime
    ) -> Arrival:
        held = self._holds.count_active(location_id, COUNTED, now)
        return Arrival(unexpected=unexpected, over_limit=space.is_over(COUNTED, held))

    def _locked_hold(self, parcel_id: UUID) -> CapacityHold | None:
        wanted = self._whereabouts(parcel_id)
        self.lock(wanted)
        return self._unmoved(parcel_id, wanted)

    def _lock(self, parcel_id: UUID, location_id: UUID) -> tuple[Space, CapacityHold | None]:
        wanted = {location_id} | self._whereabouts(parcel_id)
        spaces = {found: self._spaces.lock(found) for found in sorted(wanted)}
        space = spaces[location_id]
        if space is None:
            raise NotFound("Location not found.")
        return space, self._unmoved(parcel_id, wanted)

    def _whereabouts(self, parcel_id: UUID) -> set[UUID]:
        """Every location that counts the parcel now."""
        found = (self._holds.active_of(parcel_id), self._holds.passing_of(parcel_id))
        return {held.location_id for held in found if held}

    def _unmoved(self, parcel_id: UUID, locked: Collection[UUID]) -> CapacityHold | None:
        """Another request may have moved the parcel between looking and locking."""
        if self._whereabouts(parcel_id) - set(locked):
            raise Conflict("The parcel was just moved. Try again.", code="parcel_moved")
        return self._holds.active_of(parcel_id)

    def _leave_passing(self, parcel_id: UUID, now: datetime) -> bool:
        passing = self._holds.passing_of(parcel_id)
        if passing is None:
            return False
        passing.leave(now)
        self._holds.save_passing(passing)
        self._record_passing("capacity.passed_on", passing)
        self._close_if_drained(passing.location_id)
        return True

    def _release(self, hold: CapacityHold, action: str, now: datetime) -> None:
        hold.release(now)
        self._holds.save(hold)
        self._record(action, hold)
        self._close_if_drained(hold.location_id)

    def _close_if_drained(self, location_id: UUID) -> None:
        self._spaces.close_if_drained(location_id, self._holds.count_inside(location_id))

    def _record(self, action: str, hold: CapacityHold, **facts: Any) -> None:
        subject = Subject("capacity_hold", hold.id)
        self._audit.record(AuditRecord(action, subject, {**hold.snapshot(), **facts}))

    def _record_passing(self, action: str, parcel: PassingParcel, **facts: Any) -> None:
        subject = Subject("passing_parcel", parcel.id)
        self._audit.record(AuditRecord(action, subject, {**parcel.snapshot(), **facts}))


@dataclass(frozen=True)
class DrainLocation:
    location_id: UUID
    version: int


class DrainLocations:
    """Stops new parcels. The location closes in the same step when nothing is inside, and
    otherwise when the last parcel leaves."""

    def __init__(self, locations: DrainableLocations, spaces: HostedSpaces, holds: Holds) -> None:
        self._locations = locations
        self._spaces = spaces
        self._holds = holds

    def permit(self, location_id: UUID) -> None:
        self._locations.permit(location_id)

    def drain(self, command: DrainLocation) -> None:
        self._locations.drain(command.location_id, command.version)
        inside = self._holds.count_inside(command.location_id)
        self._spaces.close_if_drained(command.location_id, inside)
