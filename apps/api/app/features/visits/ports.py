from datetime import datetime, timedelta
from typing import Protocol
from uuid import UUID

from app.features.visits.domain import Visit
from easylocker_rules import VisitTerms


class Visits(Protocol):
    def add(self, visit: Visit) -> None:
        """One record for each device event."""

    def parcel_of(self, visit_id: UUID) -> UUID | None: ...

    def get(self, visit_id: UUID) -> Visit | None: ...

    def save(self, visit: Visit, expected_version: int) -> None: ...

    def counted_near(self, parcel_id: UUID, at: datetime, between: timedelta) -> bool:
        """Whether the parcel has a visit that began a count of its own less than this apart."""

    def is_paid_near(self, visit: Visit, between: timedelta) -> bool:
        """Whether the same rider is paid for another visit with this parcel, as near as that."""


class TermsInForce(Protocol):
    def at(self, moment: datetime) -> VisitTerms: ...

    def between(self, moment: datetime) -> timedelta: ...


class Parcels(Protocol):
    def hold(self, parcel_id: UUID) -> None:
        """Locks the parcel until the transaction ends."""

    def give_a_try_back(self, parcel_id: UUID, visit_id: UUID) -> None:
        """Harmless when the parcel has reached its end."""
