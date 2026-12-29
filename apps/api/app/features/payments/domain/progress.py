"""How far a bill is, in the words of whoever pays it."""

from collections.abc import Sequence
from dataclasses import dataclass
from enum import Enum

from app.features.payments.domain.bill import BillStatus
from app.features.payments.domain.payment import Payment, PaymentStatus
from app.features.payments.domain.provider import Because


class BillState(str, Enum):
    ASKING = "asking"
    ON_THE_PHONE = "on_the_phone"
    CHECKING = "checking"
    NOT_PAID = "not_paid"
    WITH_FINANCE = "with_finance"
    PAID = "paid"
    CLOSED = "closed"


@dataclass(frozen=True)
class Progress:
    """`may_pay_by_hand` is false as long as a prompt may still be answered, and for good once
    anything says that one was paid: two payments for one bill are what people fear most."""

    state: BillState
    because: Because | None = None
    may_ask_again: bool = False
    may_pay_by_hand: bool = False


def progress_of(status: BillStatus, payments: Sequence[Payment]) -> Progress:
    """`payments` in the order in which they were made."""
    if status is BillStatus.PAID:
        return Progress(BillState.PAID)
    if any(_needs_a_person(payment) for payment in payments):
        return Progress(BillState.WITH_FINANCE)
    if status is BillStatus.CLOSED:
        return Progress(BillState.CLOSED)
    underway = [payment for payment in payments if payment.is_underway]
    if underway:
        claimed = any(payment.evidence.claims_payment for payment in underway)
        waits = all(payment.status is PaymentStatus.PENDING for payment in underway)
        if claimed or not waits:
            return Progress(BillState.CHECKING, may_pay_by_hand=not claimed)
        is_out = any(payment.prompt_reference for payment in underway)
        return Progress(BillState.ON_THE_PHONE if is_out else BillState.ASKING)
    because = payments[-1].failed_because if payments else None
    return Progress(BillState.NOT_PAID, because, may_ask_again=True, may_pay_by_hand=True)


def _needs_a_person(payment: Payment) -> bool:
    is_open = payment.is_open and bool(payment.cases_raised)
    return is_open or payment.paid_but_unsettled
