from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from types import MappingProxyType
from typing import Any
from uuid import UUID, uuid4

from app.shared.errors import Conflict
from easylocker_rules import ParcelSize, parcel_fits

COUNTED = "any"
"""The size class of a location that counts parcels and does not sort them by size."""


class HoldKind(str, Enum):
    RESERVED = "reserved"
    OCCUPIED = "occupied"
    EVIDENCE = "evidence"


@dataclass
class CapacityHold:
    """One parcel's place at one location, until it is released. A reservation also ends by
    itself at expires_at, unless a carrier has the parcel: then it waits for the arrival, and
    expires_at is empty."""

    id: UUID
    parcel_id: UUID
    location_id: UUID
    kind: HoldKind
    size_class: str
    expires_at: datetime | None
    released_at: datetime | None
    created_at: datetime
    updated_at: datetime

    @classmethod
    def reserve(
        cls,
        parcel_id: UUID,
        location_id: UUID,
        size_class: str,
        *,
        expires_at: datetime | None,
        now: datetime,
    ) -> "CapacityHold":
        return cls(
            uuid4(),
            parcel_id,
            location_id,
            HoldKind.RESERVED,
            size_class,
            expires_at,
            None,
            now,
            now,
        )

    @classmethod
    def arrive(
        cls, parcel_id: UUID, location_id: UUID, size_class: str, now: datetime
    ) -> "CapacityHold":
        return cls(
            uuid4(), parcel_id, location_id, HoldKind.OCCUPIED, size_class, None, None, now, now
        )

    @property
    def is_there(self) -> bool:
        return self.released_at is None and self.kind is not HoldKind.RESERVED

    def has_expired(self, now: datetime) -> bool:
        return self.released_at is None and self.expires_at is not None and self.expires_at <= now

    def occupy(self, now: datetime) -> None:
        self._require_active()
        if self.kind is HoldKind.RESERVED:
            self.kind = HoldKind.OCCUPIED
            self.expires_at = None
            self.updated_at = now

    def keep_until_arrival(self, now: datetime) -> None:
        self._require_active()
        if self.expires_at is not None:
            self.expires_at = None
            self.updated_at = now

    def keep_as_evidence(self, now: datetime) -> None:
        self._require_active()
        if self.kind is HoldKind.RESERVED:
            raise Conflict("The parcel is not there yet.", code="parcel_not_there")
        self.kind = HoldKind.EVIDENCE
        self.updated_at = now

    def release(self, now: datetime) -> None:
        self._require_active()
        self.released_at = now
        self.updated_at = now

    def snapshot(self) -> dict[str, Any]:
        return {
            "parcel_id": str(self.parcel_id),
            "location_id": str(self.location_id),
            "kind": self.kind.value,
            "size_class": self.size_class,
        }

    def _require_active(self) -> None:
        if self.released_at is not None:
            raise Conflict("This place was already released.", code="hold_released")


@dataclass
class PassingParcel:
    """A parcel that is at a location on its way to somewhere else, until it leaves. It counts
    there like any other, and the place kept for it at its destination stays."""

    id: UUID
    parcel_id: UUID
    location_id: UUID
    left_at: datetime | None
    created_at: datetime
    updated_at: datetime

    @classmethod
    def arrive(cls, parcel_id: UUID, location_id: UUID, now: datetime) -> "PassingParcel":
        return cls(uuid4(), parcel_id, location_id, None, now, now)

    def leave(self, now: datetime) -> None:
        if self.left_at is not None:
            raise Conflict("The parcel already left this location.", code="hold_released")
        self.left_at = now
        self.updated_at = now

    def snapshot(self) -> dict[str, Any]:
        return {"parcel_id": str(self.parcel_id), "location_id": str(self.location_id)}


@dataclass(frozen=True)
class Space:
    """What one location can take. limits has the most parcels for each size class. A class that
    is not there has no place at all."""

    accepts_new_parcels: bool
    max_parcel: ParcelSize
    limits: Mapping[str, int] = MappingProxyType({})
    has_a_permit: bool = True

    @classmethod
    def counted(
        cls,
        *,
        accepts_new_parcels: bool,
        max_parcel: ParcelSize,
        max_parcels: int | None,
        has_a_permit: bool,
    ) -> "Space":
        limits = {COUNTED: max_parcels} if max_parcels else {}
        return cls(accepts_new_parcels, max_parcel, MappingProxyType(limits), has_a_permit)

    def admit(
        self, size: ParcelSize, size_class: str, held: int, *, on_its_way: bool = False
    ) -> None:
        """Raises unless one more parcel of this class may be reserved. One that is on its way was
        booked while there was a permit, and does not lose its place when that ends."""
        if not (self.accepts_new_parcels and (self.has_a_permit or on_its_way)):
            raise Conflict(
                "This location is not taking new parcels.", code="location_not_accepting"
            )
        if not parcel_fits(size, self.max_parcel):
            raise Conflict("The parcel does not fit there.", code="parcel_does_not_fit")
        if held >= self.limits.get(size_class, 0):
            raise Conflict("This location is full.", code="location_full")

    def is_over(self, size_class: str, held: int) -> bool:
        """A location that never agreed to a limit cannot be over it."""
        return size_class in self.limits and held > self.limits[size_class]
