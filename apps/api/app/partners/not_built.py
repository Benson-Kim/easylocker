"""What is true today of features that do not exist yet. Nothing here pretends: no code was ever
issued, no manifest printed, no locker fitted and no fee paid."""

from datetime import datetime
from uuid import UUID

from app.features.parcels.domain.facts import PaymentFacts
from app.features.parcels.domain.record import ParcelRecord
from app.shared.errors import Unavailable
from easylocker_rules import Grant


class NoFeePaid:
    """A parcel that is past BOOKED had its fee confirmed when it left that state. Until then it
    is owed, unless there is none. Nobody has paid on delivery through the platform."""

    def facts_for(self, record: ParcelRecord) -> PaymentFacts:
        settled = record.status != "BOOKED" or record.price.platform_fee.is_zero
        return PaymentFacts(settled, release_fee_outstanding=False, pay_on_delivery=None)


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
