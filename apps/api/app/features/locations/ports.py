from datetime import datetime, timedelta
from typing import Protocol
from uuid import UUID

from app.features.locations.domain.activation import ActivationRequest
from app.features.locations.domain.bookable import BookableLocation
from app.features.locations.domain.location import Location
from app.features.locations.domain.schedule import Schedule
from app.features.locations.domain.terms import PointTerms
from app.shared.access import Permission
from app.shared.scope import Scope


class Locations(Protocol):
    def add(self, location: Location) -> None:
        """Raises Conflict when the organisation already uses the code."""

    def find(self, scope: Scope, location_id: UUID) -> Location | None: ...

    def find_locked(self, scope: Scope, location_id: UUID) -> Location | None:
        """Holds the row until the transaction ends. Everything that changes what a location
        holds takes this lock first, so its limit and its closing cannot race."""

    def save(self, scope: Scope, location: Location, expected_version: int) -> None: ...

    def knows_timezone(self, name: str) -> bool:
        """The database works out opening hours too, so it must know the name as well."""


class Outages(Protocol):
    """While a location cannot be relied on. The caller holds the location's lock."""

    def keep_open(
        self, location_id: UUID, now: datetime, *, told: bool, faulty: bool
    ) -> UUID | None:
        """One is open at a time. Its id when people have to be told now, else None."""

    def close(self, location_id: UUID, now: datetime) -> UUID | None:
        """None when none was open."""


class Schedules(Protocol):
    def add(self, location_id: UUID, version: int, schedule: Schedule, now: datetime) -> None: ...

    def of(self, location: Location) -> Schedule: ...


class TermsOfLocations(Protocol):
    """The caller has already loaded the location within its scope."""

    def add(self, terms: PointTerms) -> None:
        """Raises StaleVersion when the location already has terms."""

    def of(self, location_id: UUID) -> PointTerms | None: ...

    def save(self, terms: PointTerms, expected_version: int) -> None: ...


class NoticeInForce(Protocol):
    def days(self, at: datetime) -> int:
        """How long before a shop has to hear of terms that are worse for it."""


class ActivationRequirements(Protocol):
    def unmet(self, location: Location, now: datetime) -> frozenset[str]:
        """What is missing: an active contract, a current compliance record, a paired device."""


class ActivationRequests(Protocol):
    """Lock the location before calling anything but find."""

    def add(self, request: ActivationRequest) -> None: ...

    def find(self, scope: Scope, request_id: UUID) -> ActivationRequest | None: ...

    def open_for(self, location_id: UUID) -> ActivationRequest | None: ...

    def save(self, request: ActivationRequest, expected_version: int) -> None: ...


class Permits(Protocol):
    def covers(self, location_id: UUID, now: datetime) -> bool:
        """Whether its business permit counts for as long as a new parcel would be there."""


class Standing(Protocol):
    def still_may(self, person_id: UUID, permission: Permission) -> bool:
        """Whether this person is still staff and holds the permission now."""


class InterimActivation(Protocol):
    def is_allowed(self, at: datetime) -> bool: ...


class LocationsForBooking(Protocol):
    """What booking may know about a destination. See DESIGN.md."""

    def find(self, location_id: UUID, at: datetime) -> BookableLocation | None:
        """None when it does not exist or nobody collects there."""

    def pickup_deadline(
        self, location_id: UUID, arrived_at: datetime, open_for: timedelta
    ) -> datetime:
        """Counts only the hours the location is open."""
