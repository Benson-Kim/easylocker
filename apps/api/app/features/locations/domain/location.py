from collections.abc import Collection, Mapping
from dataclasses import dataclass, replace
from datetime import datetime
from types import MappingProxyType
from typing import Any
from uuid import UUID, uuid4

from app.features.locations.domain.values import LocationDetails, LocationKind, LocationStatus
from app.shared.errors import Conflict, StaleVersion

_S = LocationStatus

ALLOWED_FROM: Mapping[LocationStatus, frozenset[LocationStatus]] = MappingProxyType(
    {
        _S.OFFLINE: frozenset({_S.ACTIVE}),
        _S.FAULT: frozenset({_S.ACTIVE, _S.OFFLINE}),
        _S.DRAINING: frozenset({_S.ACTIVE, _S.OFFLINE}),
        _S.INACTIVE: frozenset({_S.DRAINING}),
        _S.SUSPENDED: frozenset({_S.ACTIVE}),
    }
)
ACTIVATED_FROM = frozenset({_S.PLANNED, _S.INACTIVE, _S.SUSPENDED})
STANDS_STILL = frozenset({_S.OFFLINE, _S.FAULT, _S.SUSPENDED})
"""Nobody loses time to collect a parcel from a location in one of these."""
PEOPLE_ARE_TOLD = frozenset({_S.FAULT, _S.SUSPENDED})
INTERIM_FROM = frozenset({_S.PLANNED, _S.INACTIVE})
"""A suspended location had a record that lapsed. Only a new record opens it again."""


@dataclass
class Location:
    """A point, desk, hub or locker. Its status changes only through the methods below."""

    id: UUID
    organisation_id: UUID
    kind: LocationKind
    code: str
    details: LocationDetails
    status: LocationStatus
    contract_id: UUID | None
    last_contact_at: datetime | None
    schedule_version: int
    version: int
    created_at: datetime
    updated_at: datetime

    @classmethod
    def register(
        cls,
        organisation_id: UUID,
        kind: LocationKind,
        code: str,
        details: LocationDetails,
        now: datetime,
    ) -> "Location":
        return cls(
            id=uuid4(),
            organisation_id=organisation_id,
            kind=kind,
            code=code,
            details=details,
            status=_S.PLANNED,
            contract_id=None,
            last_contact_at=None,
            schedule_version=0,
            version=1,
            created_at=now,
            updated_at=now,
        )

    @property
    def accepts_new_parcels(self) -> bool:
        return self.status is _S.ACTIVE

    @property
    def is_in_service(self) -> bool:
        return self.status not in {_S.PLANNED, _S.INACTIVE}

    @property
    def time_stands_still(self) -> bool:
        return self.status in STANDS_STILL

    @property
    def people_are_told(self) -> bool:
        """A location out of contact is often back in minutes, and may still hand parcels over."""
        return self.status in PEOPLE_ARE_TOLD

    @property
    def closes_when_empty(self) -> bool:
        return self.status is _S.DRAINING

    @property
    def needs_terms(self) -> bool:
        return self.kind is LocationKind.POINT

    def require_version(self, expected: int) -> None:
        if self.version != expected:
            raise StaleVersion

    def change(self, changes: Mapping[str, Any], now: datetime) -> None:
        self.details = replace(self.details, **changes)
        self._touch(now)

    def reschedule(self, *, ever_opens: bool, now: datetime) -> None:
        """New opening hours are stored under a new schedule_version. The old ones are kept."""
        if not ever_opens and self.status not in {_S.PLANNED, _S.INACTIVE}:
            raise Conflict("A location in service needs opening hours.", code="needs_opening_hours")
        self.schedule_version += 1
        self._touch(now)

    def activate(self, unmet: Collection[str], now: datetime) -> None:
        if self.status not in ACTIVATED_FROM:
            raise self._refused(_S.ACTIVE)
        if unmet:
            raise Conflict(
                f"This location is not ready. Still missing: {', '.join(sorted(unmet))}.",
                code="location_not_ready",
            )
        self.status = _S.ACTIVE
        self._touch(now)

    def require_interim_activation(self) -> None:
        if self.status not in INTERIM_FROM:
            raise self._refused(_S.ACTIVE)

    def activate_without_records(self, unmet: Collection[str], now: datetime) -> None:
        """unmet leaves out the records two people agreed to go without."""
        self.require_interim_activation()
        self.activate(unmet, now)

    def lose_contact(self, now: datetime) -> None:
        self._enter(_S.OFFLINE, now)

    def regain_contact(self, now: datetime) -> None:
        """Only once the events the location kept while offline have been applied."""
        if self.status is not _S.OFFLINE:
            raise self._refused(_S.ACTIVE)
        self.status = _S.ACTIVE
        self.last_contact_at = now
        self._touch(now)

    def report_fault(self, now: datetime) -> None:
        self._enter(_S.FAULT, now)

    def clear_fault(self, now: datetime) -> None:
        if self.status is not _S.FAULT:
            raise self._refused(_S.ACTIVE)
        self.status = _S.ACTIVE
        self._touch(now)

    def suspend(self, now: datetime) -> None:
        """A licence, permit or registration has lapsed."""
        self._enter(_S.SUSPENDED, now)

    def drain(self, now: datetime) -> None:
        self._enter(_S.DRAINING, now)

    def close_when_empty(self, parcels_inside: int, now: datetime) -> None:
        if parcels_inside:
            raise Conflict("Parcels are still inside.", code="location_not_empty")
        self._enter(_S.INACTIVE, now)

    def snapshot(self) -> dict[str, Any]:
        return {"kind": self.kind.value, "status": self.status.value, "version": self.version}

    def _enter(self, status: LocationStatus, now: datetime) -> None:
        if self.status not in ALLOWED_FROM[status]:
            raise self._refused(status)
        self.status = status
        self._touch(now)

    def _refused(self, wanted: LocationStatus) -> Conflict:
        return Conflict(
            f"A location that is {self.status.value} cannot become {wanted.value}.",
            code="location_status",
        )

    def _touch(self, now: datetime) -> None:
        self.version += 1
        self.updated_at = now
