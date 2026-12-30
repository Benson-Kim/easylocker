"""What is true today of features that do not exist yet. Nothing here pretends: no
manifest was printed and no locker fitted."""

from collections.abc import Collection
from uuid import UUID


class NothingIsStopped:
    """Nobody can put a parcel on hold yet."""

    def among(self, parcel_ids: Collection[UUID]) -> Collection[UUID]:
        return ()


class NoPaperCodes:
    def is_printed(self, code: str, handover_id: UUID, parcel_id: UUID) -> bool:
        return False


class NoCompartments:
    def of_controller(self, location_id: UUID) -> frozenset[str]:
        return frozenset()

    def location_of(self, compartment_id: str) -> str | None:
        return None

    def is_reserved_for(self, compartment_id: str, parcel_id: str) -> bool:
        return False
