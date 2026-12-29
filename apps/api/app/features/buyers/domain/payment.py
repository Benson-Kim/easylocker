"""What the recipient pays the seller. We never hold the money, so all of it is what people said."""

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from typing import Literal

PaymentStatus = Literal["EXPECTED", "CLAIMED_PAID", "CONFIRMED", "DISPUTED", "WAIVED"]
When = Literal["not_yet", "now", "over"]
BEFORE = ("BOOKED", "READY", "IN_TRANSIT", "AT_HUB")
NOT_PAID: tuple[PaymentStatus, ...] = ("EXPECTED", "DISPUTED")


@dataclass(frozen=True)
class PayTo:
    """`number` is empty for a phone number: whoever has the parcel shows it. `name` is what the
    seller typed, and nobody checked it."""

    kind: Literal["TILL", "POCHI"]
    number: str | None = field(repr=False)
    ends_in: str
    name: str | None = field(repr=False)


@dataclass(frozen=True)
class Claim:
    """They said that they paid, and the seller has not answered."""

    at: datetime
    seller_asked_at: datetime | None
    seller_reminded_at: datetime | None
    remind_at: datetime
    wait_until: datetime
    support_asks_at: datetime
    wait_ended_at: datetime | None


@dataclass(frozen=True)
class MoneyBack:
    """For a parcel that never came to them although they had paid."""

    since: datetime
    said_repaid_at: datetime | None
    settled_at: datetime | None


@dataclass(frozen=True)
class Payment:
    amount: Decimal
    currency: str
    status: PaymentStatus
    pay_to: PayTo | None
    claim: Claim | None
    answered_at: datetime | None
    claims_left: int
    money_back: MoneyBack | None


@dataclass(frozen=True)
class PaymentPage:
    """Where to pay is shown only while the parcel can be given to them, because they look at it
    first, and never once they said that they paid. `name_withheld` when it would tell who the
    seller is, and they have not shown that they hold the phone."""

    payment: Payment
    when: When
    name_withheld: bool = False

    @property
    def pay_to(self) -> PayTo | None:
        is_open = self.when == "now" and self.payment.status in NOT_PAID
        return self.payment.pay_to if is_open and not self.name_withheld else None

    @property
    def may_say_paid(self) -> bool:
        is_open = self.when == "now" and self.payment.status in NOT_PAID
        return is_open and self.payment.claims_left > 0


def when_to_pay(status: str, *, at_a_place: bool, goes_back: bool, is_in_doubt: bool) -> When:
    if goes_back:
        return "over"
    if status in BEFORE:
        return "not_yet"
    if at_a_place and status in ("AT_POINT", "IN_LOCKER"):
        return "not_yet" if is_in_doubt else "now"
    if status == "OUT_FOR_DELIVERY":
        return "not_yet" if at_a_place else "now"
    return "over"
