from collections.abc import Sequence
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


class TakenAs(str, Enum):
    """Whose money a part of the price is once we have it. The contract with whoever does that
    part says so, and nobody else: as long as it does not, no paper of ours may claim either."""

    OURS = "ours"
    FOR_THE_CARRIER = "for_the_carrier"
    NOT_SAID = "not_said"


@dataclass(frozen=True)
class BillPart:
    """One line of the price as it was quoted, and who does the work it is for."""

    label: str
    money: Money
    payee_id: UUID
    taken_as: TakenAs


@dataclass(frozen=True)
class BillLine:
    parcel_id: UUID
    money: Money
    parts: tuple[BillPart, ...]


@dataclass
class FeeBill:
    """The price of one parcel or of several together. What is asked never changes: when a parcel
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
        if any(line.money != _sum(line.parts) for line in self.lines):
            raise InvalidPaymentError("the parts of a price do not add up to it")

    @property
    def total(self) -> Money:
        return reduce(Money.plus, (line.money for line in self.lines))

    def line_of(self, parcel_id: UUID) -> BillLine | None:
        return next((line for line in self.lines if line.parcel_id == parcel_id), None)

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


def _sum(parts: Sequence[BillPart]) -> Money | None:
    return reduce(Money.plus, (part.money for part in parts)) if parts else None
