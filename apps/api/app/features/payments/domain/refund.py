from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from uuid import UUID

from app.features.payments.domain.errors import (
    NotReturnableYetError,
    RefundSettledError,
    SamePersonError,
)
from app.features.payments.domain.money import Money


class RefundReason(str, Enum):
    CANCELLED = "cancelled"
    """The parcel was cancelled before it travelled. Only the system gives this one."""
    PAID_TWICE = "paid_twice"
    CAME_FOR_NOTHING = "came_for_nothing"
    FITS_NO_BILL = "fits_no_bill"
    SERVICE_FAILED = "service_failed"


class RefundWay(str, Enum):
    """`by_hand`: a person returns it in the provider's own portal and writes down the receipt."""

    PROVIDER = "provider"
    BY_HAND = "by_hand"


class RefundStanding(str, Enum):
    WAITS_FOR_SECOND = "waits_for_second"
    DUE = "due"
    DONE = "done"
    DECLINED = "declined"
    FAILED = "failed"


@dataclass(kw_only=True)
class GoingOut:
    """Who wanted money to leave, who agreed, and what proves that it left."""

    asked_by: UUID | None = None
    standing: RefundStanding = RefundStanding.DUE
    decided_by: UUID | None = None
    decided_at: datetime | None = None
    returned_by: UUID | None = None
    receipt: str | None = field(default=None, repr=False)
    ended_at: datetime | None = None

    def ask_a_second_person(self) -> None:
        self.standing = RefundStanding.WAITS_FOR_SECOND

    def approve(self, person: UUID, now: datetime) -> None:
        self._require(RefundStanding.WAITS_FOR_SECOND)
        if person == self.asked_by:
            raise SamePersonError("somebody else has to agree")
        self.standing, self.decided_by, self.decided_at = RefundStanding.DUE, person, now

    def decline(self, person: UUID, now: datetime) -> None:
        """Whoever asked may take it back as well."""
        self._require(RefundStanding.WAITS_FOR_SECOND)
        self.standing, self.decided_by, self.decided_at = RefundStanding.DECLINED, person, now
        self.ended_at = now

    def returned(self, receipt: str, person: UUID | None, now: datetime) -> None:
        """`person` is empty when the provider itself said so."""
        if self.standing is RefundStanding.WAITS_FOR_SECOND:
            raise NotReturnableYetError("a second person has not agreed yet")
        self._require(RefundStanding.DUE)
        self.standing, self.receipt = RefundStanding.DONE, receipt
        self.returned_by, self.ended_at = person, now

    def fail(self, now: datetime) -> None:
        self._require(RefundStanding.DUE)
        self.standing, self.ended_at = RefundStanding.FAILED, now

    def _require(self, standing: RefundStanding) -> None:
        if self.standing is not standing:
            raise RefundSettledError("this refund stands differently by now")


@dataclass
class RefundOrder(GoingOut):
    """It goes back for a payment, or for received money that never became one. No order names a
    phone: money returns the way it came."""

    id: UUID
    money: Money
    reason: RefundReason
    way: RefundWay
    created_at: datetime
    payment_id: UUID | None = None
    received_id: UUID | None = None
    parcel_id: UUID | None = None
    follows: UUID | None = None
    """The one that the provider did not take."""
    claim_id: UUID | None = None
    """People who decided a claim agreed to it."""
