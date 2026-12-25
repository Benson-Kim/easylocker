"""What is true today of features that do not exist yet. Nothing here pretends: no code was ever
issued, no manifest printed and no locker fitted."""

from datetime import datetime
from uuid import UUID

from app.shared.errors import Unavailable
from easylocker_rules import Grant


class NoGrants:
    def for_event(self, grant_id: UUID, device_id: UUID, handover_id: UUID) -> Grant | None:
        return None

    def consume(
        self, grant_id: UUID, device_id: UUID, handover_id: UUID, effective_at: datetime
    ) -> None:
        raise Unavailable("Codes cannot be used here yet.")

    def revoke_all_on(self, device_id: UUID) -> int:
        return 0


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
