from collections.abc import Collection, Mapping
from typing import Protocol
from uuid import UUID

from app.features.counter.domain import CounterReport, Said, Shelf
from app.shared.scope import Scope


class ParcelsAtShops(Protocol):
    def stay_of(self, location_id: UUID, parcel_id: UUID) -> UUID | None:
        """Locks the parcel. None when it is not at this place now."""

    def was_at(self, location_id: UUID, parcel_id: UUID) -> bool:
        """Also when it has left, to its recipient or to anybody."""

    def leave_time_to_collect(self, parcel_id: UUID) -> None:
        """Harmless when enough is left."""


class Shops(Protocol):
    def is_within(self, scope: Scope, location_id: UUID) -> bool: ...


class Cases(Protocol):
    """What staff look at. One of a kind for one parcel at a time."""

    def give_to_staff(self, parcel_id: UUID, what: Said) -> UUID:
        """The case about it, which may be open already."""

    def end_search(self, parcel_id: UUID) -> None:
        """Harmless when nobody searches for it."""


class Shelves(Protocol):
    def put(self, shelf: Shelf) -> None:
        """The last word wins."""

    def clear(self, parcel_id: UUID) -> None: ...

    def of(self, parcel_ids: Collection[UUID]) -> Mapping[UUID, Shelf]: ...


class Reports(Protocol):
    def add(self, report: CounterReport) -> None: ...
