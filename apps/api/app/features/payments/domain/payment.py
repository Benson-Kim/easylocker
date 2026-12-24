from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta
from enum import Enum
from uuid import UUID

from app.features.payments.domain.errors import (
    AlreadyPaidError,
    InvalidPaymentError,
    NotRefundableError,
    PromptUnresolvedError,
    ProviderMismatchError,
    RefundAlreadyRequestedError,
    RefundTooLargeError,
)
from app.features.payments.domain.events import (
    FinanceCaseReason,
    FinanceCaseRequired,
    PaymentDomainEvent,
    PaymentRefunded,
    PaymentSettled,
    StatusQueryDue,
)
from app.features.payments.domain.money import Money
from app.features.payments.domain.provider import (
    PromptAccepted,
    PromptRefused,
    PromptReply,
    ProviderEvent,
    StatusAnswer,
    Verdict,
)
from app.features.payments.domain.times import has_passed, require_aware


class PaymentStatus(str, Enum):
    PENDING = "pending"
    UNKNOWN = "unknown"
    PAID = "paid"
    FAILED = "failed"
    CANCELLED = "cancelled"
    EXPIRED = "expired"
    PARTIALLY_REFUNDED = "partially_refunded"
    REFUNDED = "refunded"


class Direction(str, Enum):
    IN = "in"
    OUT = "out"


class PaymentKind(str, Enum):
    PLATFORM_FEE = "platform_fee"
    STORAGE_EXTENSION = "storage_extension"
    SUBSCRIPTION = "subscription"
    SITE_RENT = "site_rent"
    PENALTY = "penalty"
    REFUND = "refund"


class SubjectKind(str, Enum):
    PARCEL = "parcel"
    INVOICE = "invoice"
    FEE_TOPUP = "fee_topup"


class PaymentMethod(str, Enum):
    MPESA_STK = "mpesa_stk"
    MPESA_PAYBILL = "mpesa_paybill"
    BANK_TRANSFER = "bank_transfer"
    CARD = "card"


class Disposition(str, Enum):
    MOVED = "moved"
    RECORDED = "recorded"
    DUPLICATE = "duplicate"
    IGNORED = "ignored"


class RefundState(str, Enum):
    HELD = "held"
    PAID = "paid"
    RELEASED = "released"


_OPEN = frozenset({PaymentStatus.PENDING, PaymentStatus.UNKNOWN})
_CLOSED_UNPAID = frozenset({PaymentStatus.FAILED, PaymentStatus.CANCELLED, PaymentStatus.EXPIRED})
_REFUNDABLE = frozenset({PaymentStatus.PAID, PaymentStatus.PARTIALLY_REFUNDED})
_PAYER_CHOOSES_AMOUNT = frozenset({PaymentMethod.MPESA_PAYBILL, PaymentMethod.BANK_TRANSFER})
_REPEATABLE = frozenset({PaymentKind.STORAGE_EXTENSION})
_STATUS_FOR = {
    Verdict.PAID: PaymentStatus.PAID,
    Verdict.FAILED: PaymentStatus.FAILED,
    Verdict.CANCELLED: PaymentStatus.CANCELLED,
    Verdict.EXPIRED: PaymentStatus.EXPIRED,
}


@dataclass(frozen=True)
class PaymentSubject:
    kind: SubjectKind
    id: UUID


@dataclass(frozen=True)
class PaymentTerms:
    """Everything fixed when the payment is created."""

    subject: PaymentSubject
    kind: PaymentKind
    direction: Direction
    money: Money
    method: PaymentMethod
    provider: str
    idempotency_key: str
    payer_phone: str | None = field(default=None, repr=False)
    refund_of: UUID | None = None

    def __post_init__(self) -> None:
        if self.money.is_zero():
            raise InvalidPaymentError("a payment must be more than zero")
        if not self.idempotency_key or not self.provider:
            raise InvalidPaymentError("a payment needs an idempotency key and a provider")
        is_refund = self.kind is PaymentKind.REFUND
        if is_refund != (self.direction is Direction.OUT) or is_refund != (
            self.refund_of is not None
        ):
            raise InvalidPaymentError("only a refund of a payment sends money out")


@dataclass(frozen=True)
class RefundLine:
    idempotency_key: str
    money: Money
    state: RefundState = RefundState.HELD


@dataclass(frozen=True)
class Outcome:
    disposition: Disposition
    events: tuple[PaymentDomainEvent, ...] = ()


@dataclass
class Payment:
    id: UUID
    terms: PaymentTerms
    created_at: datetime
    status: PaymentStatus = PaymentStatus.PENDING
    prompt_reference: str | None = None
    receipt: str | None = field(default=None, repr=False)
    unknown_since: datetime | None = None
    settled_at: datetime | None = None
    seen_event_ids: frozenset[str] = frozenset()
    cases_raised: frozenset[FinanceCaseReason] = frozenset()
    refunds: dict[UUID, RefundLine] = field(default_factory=dict)

    def __post_init__(self) -> None:
        require_aware(self.created_at)

    @property
    def is_open(self) -> bool:
        return self.status in _OPEN

    @property
    def refundable(self) -> Money:
        """What may still be sent back, counting refunds whose result is not known yet."""
        if self.status not in _REFUNDABLE:
            return Money.zero(self.terms.money.currency)
        return self.terms.money.less(self._refund_total(RefundState.HELD, RefundState.PAID))

    def ensure_allows_another_charge(self, kind: PaymentKind) -> None:
        if self.is_open or FinanceCaseReason.PAID_AFTER_CLOSING in self.cases_raised:
            raise PromptUnresolvedError("an earlier payment is not settled yet")
        if self.status in _REFUNDABLE and self.terms.kind is kind and kind not in _REPEATABLE:
            raise AlreadyPaidError("this has already been paid")

    def note_prompt_reply(self, reply: PromptReply, now: datetime) -> Outcome:
        """The provider's immediate reply to our request. Acceptance is not payment."""
        require_aware(now)
        if isinstance(reply, PromptAccepted):
            self._require_same_prompt(self.terms.provider, reply.prompt_reference)
            self.prompt_reference = reply.prompt_reference
            return Outcome(Disposition.RECORDED)
        if not self.is_open:
            return Outcome(Disposition.IGNORED)
        never_reached_provider = self.prompt_reference is None and not self.seen_event_ids
        if isinstance(reply, PromptRefused) and never_reached_provider:
            return self._settle(PaymentStatus.FAILED, now)
        return Outcome(Disposition.RECORDED, (StatusQueryDue(self.id),))

    def apply_event(self, event: ProviderEvent) -> Outcome:
        self._require_same_prompt(event.provider, event.prompt_reference)
        if event.event_id in self.seen_event_ids:
            return Outcome(Disposition.DUPLICATE)
        self.seen_event_ids |= {event.event_id}
        if not self.is_open:
            contradicted = event.verdict is Verdict.PAID and self.status in _CLOSED_UNPAID
            return Outcome(Disposition.IGNORED, (StatusQueryDue(self.id),) if contradicted else ())
        cases: tuple[PaymentDomainEvent, ...] = ()
        if event.amount is not None and event.amount != self.terms.money:
            cases = self._raise_case(FinanceCaseReason.AMOUNT_NOT_CONFIRMED)
        return Outcome(Disposition.RECORDED, (StatusQueryDue(self.id), *cases))

    def apply_status_answer(self, answer: StatusAnswer) -> Outcome:
        self._require_same_prompt(answer.provider, answer.prompt_reference)
        if not self.is_open:
            contradicted = answer.verdict is Verdict.PAID and self.status in _CLOSED_UNPAID
            return Outcome(
                Disposition.IGNORED,
                self._raise_case(FinanceCaseReason.PAID_AFTER_CLOSING) if contradicted else (),
            )
        if answer.prompt_reference is not None:
            self.prompt_reference = answer.prompt_reference
        if answer.verdict is Verdict.UNDECIDED:
            return Outcome(Disposition.RECORDED)
        if answer.verdict is Verdict.PAID:
            if not self._amount_is_confirmed(answer.amount):
                return self._hold_for_finance(answer.answered_at)
            self.receipt = answer.receipt
        return self._settle(_STATUS_FOR[answer.verdict], answer.answered_at)

    def stop_waiting(self, now: datetime, callback_wait: timedelta) -> Outcome:
        waited = has_passed(self.created_at, callback_wait, now)
        if self.status is not PaymentStatus.PENDING or not waited:
            return Outcome(Disposition.IGNORED)
        self._become_unknown(now)
        return Outcome(Disposition.MOVED, (StatusQueryDue(self.id),))

    def check_unknown_deadline(self, now: datetime, deadline: timedelta) -> Outcome:
        if self.status is not PaymentStatus.UNKNOWN or self.unknown_since is None:
            return Outcome(Disposition.IGNORED)
        if not has_passed(self.unknown_since, deadline, now):
            return Outcome(Disposition.IGNORED)
        return Outcome(Disposition.RECORDED, self._raise_case(FinanceCaseReason.UNRESOLVED))

    def request_refund(
        self, refund_id: UUID, money: Money, idempotency_key: str, now: datetime
    ) -> "Payment":
        """Holds the amount here until the refund's own payment is settled."""
        if self.terms.kind is PaymentKind.REFUND:
            raise NotRefundableError("a refund cannot be refunded")
        if refund_id in self.refunds or any(
            line.idempotency_key == idempotency_key for line in self.refunds.values()
        ):
            raise RefundAlreadyRequestedError("this refund was already requested")
        if self.status not in _REFUNDABLE:
            raise NotRefundableError("only a paid payment can be refunded")
        if money.exceeds(self.refundable):
            raise RefundTooLargeError("a refund cannot exceed what is left of the payment")
        refund = Payment(
            refund_id,
            replace(
                self.terms,
                kind=PaymentKind.REFUND,
                direction=Direction.OUT,
                money=money,
                idempotency_key=idempotency_key,
                refund_of=self.id,
            ),
            now,
        )
        self.refunds[refund_id] = RefundLine(idempotency_key, money)
        return refund

    def note_refund(self, refund: "Payment") -> Outcome:
        """Reads the refund's own settled state, which only its provider can have moved."""
        line = self.refunds.get(refund.id)
        if line is None or refund.terms.refund_of != self.id or refund.terms.money != line.money:
            raise NotRefundableError("this refund does not belong to the payment")
        if line.state is RefundState.PAID:
            return Outcome(Disposition.IGNORED)
        self.refunds[refund.id] = replace(line, state=refund._as_refund_state())
        if refund.status is not PaymentStatus.PAID:
            return Outcome(Disposition.RECORDED)
        everything_returned = self._refund_total(RefundState.PAID) == self.terms.money
        self.status = (
            PaymentStatus.REFUNDED if everything_returned else PaymentStatus.PARTIALLY_REFUNDED
        )
        return Outcome(Disposition.MOVED, (PaymentRefunded(self.id, refund.id, self.status.value),))

    def _as_refund_state(self) -> RefundState:
        if self.status is PaymentStatus.PAID:
            return RefundState.PAID
        money_may_have_left = self.is_open or (
            FinanceCaseReason.PAID_AFTER_CLOSING in self.cases_raised
        )
        return RefundState.HELD if money_may_have_left else RefundState.RELEASED

    def _refund_total(self, *states: RefundState) -> Money:
        total = Money.zero(self.terms.money.currency)
        for line in self.refunds.values():
            if line.state in states:
                total = total.plus(line.money)
        return total

    def _require_same_prompt(self, provider: str, reference: str | None) -> None:
        if provider != self.terms.provider:
            raise ProviderMismatchError("the message comes from another provider")
        if None not in (reference, self.prompt_reference) and reference != self.prompt_reference:
            raise ProviderMismatchError("the message is about another prompt")

    def _amount_is_confirmed(self, amount: Money | None) -> bool:
        if amount is None:
            return self.terms.method not in _PAYER_CHOOSES_AMOUNT
        return amount == self.terms.money

    def _hold_for_finance(self, now: datetime) -> Outcome:
        if self.status is PaymentStatus.PENDING:
            self._become_unknown(now)
        return Outcome(
            Disposition.RECORDED, self._raise_case(FinanceCaseReason.AMOUNT_NOT_CONFIRMED)
        )

    def _raise_case(self, reason: FinanceCaseReason) -> tuple[PaymentDomainEvent, ...]:
        if reason in self.cases_raised:
            return ()
        self.cases_raised |= {reason}
        return (FinanceCaseRequired(self.id, reason),)

    def _become_unknown(self, now: datetime) -> None:
        self.status = PaymentStatus.UNKNOWN
        self.unknown_since = now

    def _settle(self, status: PaymentStatus, now: datetime) -> Outcome:
        self.status = status
        self.settled_at = now
        return Outcome(Disposition.MOVED, (PaymentSettled(self.id, status.value),))
