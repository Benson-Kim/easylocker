from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from functools import reduce
from uuid import UUID

from app.features.payments.domain.errors import BillNotOpenError, InvalidPaymentError
from app.features.payments.domain.money import Money

MOST_LINES = 50


class BillStatus(str, Enum):
    OPEN = "open"
    PAID = "paid"
    CLOSED = "closed"


@dataclass(frozen=True)
class BillLine:
    parcel_id: UUID
    money: Money


@dataclass
class FeeBill:
    """Our fee for one parcel or for several together. What is asked never changes: when a parcel
    drops out, the bill is closed and another one is made. While it is open or paid no other bill
    holds its parcels."""

    id: UUID
    seller_id: UUID
    reference: str
    lines: tuple[BillLine, ...]
    asked_by: UUID | None
    created_at: datetime
    status: BillStatus = BillStatus.OPEN
    paid_by: UUID | None = None
    ended_at: datetime | None = None

    def __post_init__(self) -> None:
        parcels = {line.parcel_id for line in self.lines}
        if not 1 <= len(self.lines) <= MOST_LINES or len(parcels) != len(self.lines):
            raise InvalidPaymentError("a bill is for 1 to 50 different parcels")
        if any(line.money.is_zero() for line in self.lines):
            raise InvalidPaymentError("nothing is due for one of the parcels")

    @property
    def total(self) -> Money:
        return reduce(Money.plus, (line.money for line in self.lines))

    @property
    def parcel_ids(self) -> list[UUID]:
        return [line.parcel_id for line in self.lines]

    def close(self, now: datetime) -> None:
        """Nobody pays it any more. Only when nothing is underway for it."""
        if self.status is not BillStatus.OPEN:
            raise BillNotOpenError("this bill has ended")
        self.status, self.ended_at = BillStatus.CLOSED, now

    def pay(self, payment_id: UUID, now: datetime) -> None:
        """Money that came late still pays a bill that was given up, unless its parcels are on
        another one. The caller has looked."""
        if self.status is BillStatus.PAID:
            raise BillNotOpenError("this bill is paid")
        self.status, self.paid_by, self.ended_at = BillStatus.PAID, payment_id, now
