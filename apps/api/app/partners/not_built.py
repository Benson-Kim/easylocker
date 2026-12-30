"""What is true today of features that do not exist yet. Nothing here pretends: no
manifest was printed and no locker fitted."""

from datetime import datetime
from uuid import UUID

from app.features.payments.domain.bill import TakenAs
from app.features.payments.ports import PayableClaim

OUR_FEE = "platform_fee"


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


class NoCarriageContracts:
    """No contract with a carrier or a shop is kept here yet, so nobody has said whether we sell
    the carriage and buy it from them, or are their agent and take their part for them. Our own
    fee is ours either way."""

    def taken_as(self, payee_id: UUID, label: str, at: datetime) -> TakenAs:
        return TakenAs.OURS if label == OUR_FEE else TakenAs.NOT_SAID


class NoClaims:
    """No claim is decided here yet, so nothing is to be paid out."""

    def payable(self, claim_id: UUID) -> PayableClaim | None:
        return None

    def paid(self, claim_id: UUID, part: str, reference: str, paid_at: datetime) -> None:
        raise AssertionError("nothing was payable")
