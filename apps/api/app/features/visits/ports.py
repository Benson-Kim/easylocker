from collections.abc import Sequence
from datetime import datetime, timedelta
from typing import Protocol
from uuid import UUID

from app.features.visits.domain import StopTerms, Visit
from easylocker_rules import VisitTerms


class Visits(Protocol):
    def add(self, visit: Visit) -> None:
        """One record for each device event."""

    def parcel_of(self, visit_id: UUID) -> UUID | None: ...

    def get(self, visit_id: UUID) -> Visit | None: ...

    def save(self, visit: Visit, expected_version: int) -> None: ...

    def counted_near(self, parcel_id: UUID, at: datetime, between: timedelta) -> bool:
        """Whether the parcel has a visit that began a count of its own less than this apart."""

    def one_at_a_time(self, rider_id: UUID) -> None:
        """Nobody else settles the pay of this rider until the transaction ends."""

    def paid_near(self, visit: Visit, between: timedelta) -> Visit | None:
        """The visit with this parcel that the same rider is paid for, as near as that."""

    def around(self, visit: Visit, pause: timedelta) -> Sequence[Visit]:
        """What the same rider told of other parcels at the same visit or about that time, and is
        paid for or may be. Those that are paid come first."""

    def paid_with(self, visit_id: UUID) -> Sequence[Visit]: ...


class TermsInForce(Protocol):
    def at(self, moment: datetime) -> VisitTerms: ...

    def between(self, moment: datetime) -> timedelta: ...

    def of_a_stop(self, moment: datetime) -> StopTerms: ...


class Doors(Protocol):
    def metres_between(self, parcel_id: UUID, other_id: UUID) -> int | None:
        """Between the places the two parcels go to. None when either is not on the map."""


class Parcels(Protocol):
    def hold(self, parcel_id: UUID) -> None:
        """Locks the parcel until the transaction ends."""

    def give_a_try_back(self, parcel_id: UUID, visit_id: UUID) -> None:
        """Harmless when the parcel has reached its end."""
