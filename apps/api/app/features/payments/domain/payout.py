"""Money that a claim decided, to the number that the seller gave us before."""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from uuid import UUID

from app.features.payments.domain.money import Money
from app.features.payments.domain.refund import GoingOut, RefundStanding, RefundWay


class NumberStanding(str, Enum):
    READY = "ready"
    TOO_NEW = "too_new"
    CHANGED_SINCE = "changed_since"
    """It is newer than the claim. Whoever took over an account would change exactly this."""


@dataclass(frozen=True)
class PayoutNumber:
    id: UUID
    seller_id: UUID
    version: int
    phone: str = field(repr=False)
    registered_name: str = field(repr=False)
    set_by: UUID | None
    set_at: datetime
    ended_at: datetime | None = None

    def usable_from(self, wait: timedelta) -> datetime:
        return self.set_at + wait

    def standing(self, claimed_at: datetime, wait: timedelta, now: datetime) -> NumberStanding:
        if now < self.usable_from(wait):
            return NumberStanding.TOO_NEW
        if self.set_at >= claimed_at:
            return NumberStanding.CHANGED_SINCE
        return NumberStanding.READY


@dataclass
class PayoutOrder(GoingOut):
    """It has the id of its own payment. The number is the one that was looked at when it was
    asked for."""

    id: UUID
    claim_id: UUID
    parcel_id: UUID
    seller_id: UUID
    number_id: UUID
    money: Money
    way: RefundWay
    created_at: datetime

    def decline(self, person: UUID, now: datetime) -> None:
        """Also one by hand that nobody has sent yet."""
        if self.standing is RefundStanding.DUE and self.way is RefundWay.BY_HAND:
            self.standing = RefundStanding.WAITS_FOR_SECOND
        super().decline(person, now)
