from dataclasses import dataclass
from enum import Enum
from uuid import UUID


class FinanceCaseReason(str, Enum):
    UNRESOLVED = "unresolved"
    AMOUNT_NOT_CONFIRMED = "amount_not_confirmed"
    PAID_AFTER_CLOSING = "paid_after_closing"
    PAID_TWICE = "paid_twice"
    RECEIPT_CONFLICT = "receipt_conflict"
    OVER_REFUNDED = "over_refunded"
    CONTRADICTED = "contradicted"
    PAID_FOR_NOTHING = "paid_for_nothing"


@dataclass(frozen=True)
class PaymentRequested:
    payment_id: UUID


@dataclass(frozen=True)
class StatusQueryDue:
    payment_id: UUID


@dataclass(frozen=True)
class PaymentSettled:
    payment_id: UUID
    status: str


@dataclass(frozen=True)
class PaymentRefunded:
    payment_id: UUID
    refund_id: UUID
    status: str


@dataclass(frozen=True)
class FinanceCaseRequired:
    payment_id: UUID
    reason: FinanceCaseReason


PaymentDomainEvent = (
    PaymentRequested | StatusQueryDue | PaymentSettled | PaymentRefunded | FinanceCaseRequired
)
