from collections.abc import Sequence
from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta
from enum import Enum
from uuid import UUID

from app.features.payments.domain.errors import (
    AlreadyPaidError,
    AmountDisputedError,
    IdempotencyKeyReusedError,
    InvalidPaymentError,
    NothingHeldError,
    NotRefundableError,
    PromptAlreadySentError,
    PromptUnresolvedError,
    ProviderMismatchError,
    ReceiptMissingError,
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
from app.features.payments.domain.evidence import Evidence
from app.features.payments.domain.money import Money
from app.features.payments.domain.provider import (
    Because,
    PromptAccepted,
    PromptRefused,
    PromptReply,
    ProviderEvent,
    StatusAnswer,
    Verdict,
)
from app.features.payments.domain.query_budget import QueryBudget, QueryDecision, decide_query
from app.features.payments.domain.terms import Direction, PaymentKind, PaymentTerms
from app.features.payments.domain.times import has_passed, require_aware

Events = tuple[PaymentDomainEvent, ...]


class PaymentStatus(str, Enum):
    PENDING = "pending"
    UNKNOWN = "unknown"
    PAID = "paid"
    FAILED = "failed"
    CANCELLED = "cancelled"
    EXPIRED = "expired"
    PARTIALLY_REFUNDED = "partially_refunded"
    REFUNDED = "refunded"


class Disposition(str, Enum):
    MOVED = "moved"
    RECORDED = "recorded"
    DUPLICATE = "duplicate"
    IGNORED = "ignored"


class RefundState(str, Enum):
    HELD = "held"
    PAID = "paid"
    RELEASED = "released"


SILENT_FOR = timedelta(hours=1)
_OPEN = frozenset({PaymentStatus.PENDING, PaymentStatus.UNKNOWN})
_CLOSED_UNPAID = frozenset({PaymentStatus.FAILED, PaymentStatus.CANCELLED, PaymentStatus.EXPIRED})
_REFUNDABLE = frozenset({PaymentStatus.PAID, PaymentStatus.PARTIALLY_REFUNDED})
_STATUS_FOR = {
    Verdict.FAILED: PaymentStatus.FAILED,
    Verdict.CANCELLED: PaymentStatus.CANCELLED,
    Verdict.EXPIRED: PaymentStatus.EXPIRED,
}


@dataclass(frozen=True)
class RefundLine:
    """`returns_held_money` marks money that never became part of the payment."""

    idempotency_key: str
    money: Money
    state: RefundState = RefundState.HELD
    returns_held_money: bool = False


@dataclass(frozen=True)
class RefundStart:
    """`refund` is None when this key already started the refund with this id."""

    refund_id: UUID
    refund: "Payment | None"


@dataclass(frozen=True)
class QueryStart:
    decision: QueryDecision
    events: Events = ()


@dataclass(frozen=True)
class Outcome:
    disposition: Disposition
    events: Events = ()


@dataclass
class Payment:
    """One intent to move money. `held_money` arrived, but no rule lets it settle the payment."""

    id: UUID
    terms: PaymentTerms
    created_at: datetime
    status: PaymentStatus = PaymentStatus.PENDING
    prompt_sent_at: datetime | None = None
    prompt_reference: str | None = None
    first_heard_at: datetime | None = None
    unknown_since: datetime | None = None
    settled_at: datetime | None = None
    confirmed_at: datetime | None = None
    """When the provider first said that the money is there. A statement dates it by this, so that
    no month changes later."""
    failed_because: Because | None = None
    evidence: Evidence = field(default_factory=Evidence)
    paid_but_unsettled: bool = False
    held_money: Money | None = None
    query_due: bool = False
    queries_asked: int = 0
    next_query_at: datetime | None = None
    open_query_ids: frozenset[UUID] = frozenset()
    seen_event_ids: frozenset[str] = frozenset()
    cases_raised: frozenset[FinanceCaseReason] = frozenset()
    refunds: dict[UUID, RefundLine] = field(default_factory=dict)

    def __post_init__(self) -> None:
        require_aware(self.created_at)

    @property
    def is_open(self) -> bool:
        return self.status in _OPEN

    @property
    def is_underway(self) -> bool:
        """Money may still come for it, so nothing else may be asked for the same thing."""
        return self.is_open or self.paid_but_unsettled

    @property
    def holds_paid_charge(self) -> bool:
        return self.terms.direction is Direction.IN and self.status in _REFUNDABLE

    @property
    def refundable(self) -> Money:
        """What may still be sent back, counting refunds whose result is not known yet."""
        if self.status not in _REFUNDABLE:
            return Money.zero(self.terms.money.currency)
        return self._received.less(self._refund_total(RefundState.HELD, RefundState.PAID))

    def ensure_allows_another_charge(self, terms: PaymentTerms) -> None:
        if self.paid_but_unsettled:
            raise PromptUnresolvedError("money for an earlier payment is still held")
        if self.is_open and not self._may_run_beside(terms):
            raise PromptUnresolvedError("an earlier payment is not settled yet")
        if self.status in _REFUNDABLE and self.terms.kind is terms.kind:
            raise AlreadyPaidError("this has already been paid")

    def begin_prompt(self, now: datetime) -> None:
        """Commit this before calling the provider. After a crash we ask, and never send again."""
        require_aware(now)
        if self.terms.payer_starts:
            raise InvalidPaymentError("the payer starts this payment, not a prompt")
        if self.prompt_sent_at is not None or self.status is not PaymentStatus.PENDING:
            raise PromptAlreadySentError("this payment already had its prompt")
        self.prompt_sent_at = now

    def note_prompt_reply(
        self, reply: PromptReply, now: datetime, *, is_our_reference: bool = False
    ) -> Outcome:
        """The provider's immediate reply to our request. Acceptance is not payment. A payout goes
        out under a reference of our own, so having one does not mean that it arrived."""
        require_aware(now)
        if self.prompt_sent_at is None:
            raise InvalidPaymentError("no prompt was sent")
        if isinstance(reply, PromptAccepted):
            self._require_same_prompt(reply.prompt_reference)
            self.prompt_reference = reply.prompt_reference
            return Outcome(Disposition.RECORDED)
        if not self.is_open:
            return Outcome(Disposition.IGNORED)
        certainly_not_sent = (
            isinstance(reply, PromptRefused)
            and self.status is PaymentStatus.PENDING
            and (self.prompt_reference is None or is_our_reference)
            and self.first_heard_at is None
        )
        if certainly_not_sent:
            self.failed_because = reply.because  # type: ignore[union-attr]
            return self._settle(PaymentStatus.FAILED, now)
        has_none = self.prompt_reference is None or is_our_reference
        moved = self.status is PaymentStatus.PENDING and has_none
        if moved:
            self._become_unknown(now)
        return Outcome(Disposition.MOVED if moved else Disposition.RECORDED, self._ask())

    def apply_event(self, event: ProviderEvent) -> Outcome:
        """Keep what a callback says and ask the provider. A callback never settles anything."""
        self._require_provider(event.provider)
        if not self.terms.payer_starts:
            self._require_same_prompt(event.prompt_reference)
        if event.event_id in self.seen_event_ids:
            return Outcome(Disposition.DUPLICATE)
        self.seen_event_ids |= {event.event_id}
        if self.first_heard_at is None:
            self.first_heard_at = event.received_at
            self.next_query_at = None
        cases: Events = ()
        if event.verdict is Verdict.PAID:
            cases = self._check_receipt(event.receipt)
            self.evidence = self.evidence.with_report(self.terms.money, event.amount, event.receipt)
            cases += self._check_amount()
        if self.is_open:
            return Outcome(Disposition.RECORDED, self._ask() + cases)
        contradicted = event.verdict is Verdict.PAID and self.status in _CLOSED_UNPAID
        return Outcome(Disposition.IGNORED, (self._ask() if contradicted or cases else ()) + cases)

    def begin_query(
        self,
        query_id: UUID,
        now: datetime,
        provider_queries: Sequence[datetime],
        budget: QueryBudget,
        jitter: float,
    ) -> QueryStart:
        """Commit this before asking. Only an answer to a query begun here can settle."""
        require_aware(now)
        if not (self.is_open or self.query_due):
            return QueryStart(QueryDecision(allowed=False))
        decision = decide_query(
            self.queries_asked, self.next_query_at, provider_queries, budget, now
        )
        if decision.exhausted:
            return QueryStart(decision, self._raise_case(FinanceCaseReason.UNRESOLVED))
        if decision.allowed:
            wait = budget.wait_after(self.queries_asked + 1, jitter)
            self.queries_asked += 1
            self.next_query_at = now + wait
            self.open_query_ids |= {query_id}
            self.query_due = False
        return QueryStart(decision)

    def renew_queries(self) -> Outcome:
        """Finance asks for another round once the budget is spent. It moves nothing by itself."""
        self.queries_asked = 0
        self.next_query_at = None
        self.query_due = False
        return Outcome(Disposition.RECORDED, self._ask())

    def apply_status_answer(self, answer: StatusAnswer) -> Outcome:
        self._require_provider(answer.provider)
        if answer.payment_id != self.id:
            raise ProviderMismatchError("the answer is about another payment")
        self._require_same_prompt(answer.prompt_reference)
        if answer.verdict is not Verdict.UNDECIDED and answer.prompt_reference is None:
            raise ProviderMismatchError("the answer does not name a prompt")
        says_paid = answer.verdict is Verdict.PAID
        if answer.query_id not in self.open_query_ids:
            worth_asking = self.is_open or (says_paid and self.status in _CLOSED_UNPAID)
            return Outcome(Disposition.IGNORED, self._ask() if worth_asking else ())
        self.open_query_ids -= {answer.query_id}
        if answer.verdict is Verdict.UNDECIDED:
            return Outcome(Disposition.RECORDED, self._ask() if self._wants_an_answer else ())
        self.prompt_reference = answer.prompt_reference
        if says_paid:
            return self._note_success(answer)
        if not self.is_open:
            return Outcome(Disposition.IGNORED)
        if self.paid_but_unsettled:
            return Outcome(Disposition.RECORDED, self._ask() if self._wants_an_answer else ())
        if self.evidence.claims_payment and not answer.denies_report:
            return self._note_contradiction(answer.answered_at)
        self.failed_because = answer.because
        return self._settle(_STATUS_FOR[answer.verdict], answer.answered_at)

    def apply_listed(self, query_id: UUID, money: Money, receipt: str, now: datetime) -> Outcome:
        """We asked the provider for everything that came in, and this payment is in its answer."""
        self.open_query_ids |= {query_id}
        reference = self.prompt_reference or f"listed:{self.id}"
        return self.apply_status_answer(
            StatusAnswer(
                query_id,
                self.id,
                self.terms.provider,
                Verdict.PAID,
                now,
                reference,
                money,
                receipt,
            )
        )

    def apply_refund_result(self, query_id: UUID, event: ProviderEvent) -> Outcome:
        """The provider answers our own request to send money back. It names that request by an id
        that only the two of us have seen, so this is an answer and no hint."""
        if self.terms.direction is not Direction.OUT or self.prompt_reference is None:
            raise InvalidPaymentError("no refund was asked for")
        self.seen_event_ids |= {event.event_id}
        self.open_query_ids |= {query_id}
        return self.apply_status_answer(
            StatusAnswer(
                query_id,
                self.id,
                event.provider,
                event.verdict,
                event.received_at,
                event.prompt_reference,
                event.amount,
                event.receipt,
                Because.NOT_SAID,
            )
        )

    def note_returned_by_hand(self, receipt: str, now: datetime) -> Outcome:
        """A person returned it in the provider's portal. Their word is kept as a report."""
        if self.terms.direction is not Direction.OUT or not self.is_open:
            raise InvalidPaymentError("nothing is to be returned here")
        self.evidence = self.evidence.with_report(self.terms.money, self.terms.money, receipt)
        return self._settle(PaymentStatus.PAID, now)

    def withdraw_refund(self, now: datetime) -> Outcome:
        """It was declined before anything left."""
        if self.terms.direction is not Direction.OUT or self.prompt_sent_at is not None:
            raise InvalidPaymentError("this refund may have left")
        return self._settle(PaymentStatus.CANCELLED, now)

    def stop_waiting(self, now: datetime, callback_wait: timedelta) -> Outcome:
        """Waiting starts with our prompt, or with the first word of a payer's own transfer."""
        since = self.prompt_sent_at or self.first_heard_at
        if self.status is not PaymentStatus.PENDING or since is None:
            return Outcome(Disposition.IGNORED)
        if not has_passed(since, callback_wait, now):
            return Outcome(Disposition.IGNORED)
        self._become_unknown(now)
        return Outcome(Disposition.MOVED, self._ask())

    def check_unknown_deadline(self, now: datetime, deadline: timedelta) -> Outcome:
        if self.status is not PaymentStatus.UNKNOWN or self.unknown_since is None:
            return Outcome(Disposition.IGNORED)
        if not has_passed(self.unknown_since, deadline, now):
            return Outcome(Disposition.IGNORED)
        return Outcome(Disposition.RECORDED, self._raise_case(FinanceCaseReason.UNRESOLVED))

    def note_paid_for_nothing(self) -> Events:
        """What it was for is paid, given up or cancelled by now, so this has to be refunded."""
        return self._raise_case(FinanceCaseReason.PAID_FOR_NOTHING)

    def note_paid_twice(self) -> Events:
        """Another payment already covers this charge, so this one has to be refunded."""
        return self._raise_case(FinanceCaseReason.PAID_TWICE)

    def accept_held_money(self, now: datetime) -> Outcome:
        """Finance lets confirmed money settle a payment that had already closed."""
        require_aware(now)
        if self.held_money is None:
            raise NothingHeldError("the provider has confirmed no money to accept")
        if self._is_returning_held_money():
            raise RefundAlreadyRequestedError("the held money is being returned")
        if self.held_money != self.terms.money:
            raise AmountDisputedError("the held money is not the amount due")
        self._release_held_money()
        return self._settle(PaymentStatus.PAID, now)

    def return_held_money(
        self, refund_id: UUID, idempotency_key: str, now: datetime
    ) -> RefundStart:
        """Finance sends confirmed money back when it cannot settle the payment."""
        if self.terms.kind is PaymentKind.REFUND:
            raise NotRefundableError("a refund cannot be refunded")
        repeated = self._refund_started_by(idempotency_key, self.held_money)
        if repeated is not None:
            return RefundStart(repeated, None)
        if self.held_money is None:
            raise NothingHeldError("the provider has confirmed no money to return")
        if self._is_returning_held_money():
            raise RefundAlreadyRequestedError("the held money is being returned")
        return self._start_refund(refund_id, self.held_money, idempotency_key, now, held=True)

    def request_refund(
        self, refund_id: UUID, money: Money, idempotency_key: str, now: datetime
    ) -> RefundStart:
        """Holds the amount here until the refund's own payment is settled."""
        if self.terms.kind is PaymentKind.REFUND:
            raise NotRefundableError("a refund cannot be refunded")
        repeated = self._refund_started_by(idempotency_key, money)
        if repeated is not None:
            return RefundStart(repeated, None)
        if self.status not in _REFUNDABLE:
            raise NotRefundableError("only a paid payment can be refunded")
        if self.evidence.is_only_a_contradiction(self.terms.money):
            raise AmountDisputedError("the amount received is not confirmed")
        if money.exceeds(self.refundable):
            raise RefundTooLargeError("a refund cannot exceed what is left of the payment")
        return self._start_refund(refund_id, money, idempotency_key, now, held=False)

    def note_refund(self, refund: "Payment") -> Outcome:
        """Reads the refund's own settled state, which only its provider can have moved."""
        line = self.refunds.get(refund.id)
        if line is None or refund.terms.refund_of != self.id or refund.terms.money != line.money:
            raise NotRefundableError("this refund does not belong to the payment")
        if line.state is RefundState.PAID:
            return Outcome(Disposition.IGNORED)
        self.refunds[refund.id] = replace(line, state=refund.as_refund_state())
        if refund.status is not PaymentStatus.PAID:
            return Outcome(Disposition.RECORDED)
        events: Events = ()
        if line.returns_held_money:
            self._release_held_money()
            if self.is_open:
                settled_at = refund.settled_at or refund.created_at
                events = self._settle(PaymentStatus.FAILED, settled_at).events
        else:
            returned = self._refund_total(RefundState.PAID)
            some_left = self._received.exceeds(returned)
            self.status = PaymentStatus.PARTIALLY_REFUNDED if some_left else PaymentStatus.REFUNDED
            if returned.exceeds(self._received):
                events = self._raise_case(FinanceCaseReason.OVER_REFUNDED)
        refunded = PaymentRefunded(self.id, refund.id, self.status.value)
        return Outcome(Disposition.MOVED, (refunded, *events))

    @property
    def _wants_an_answer(self) -> bool:
        if self.paid_but_unsettled:
            return self.held_money is None
        return self.is_open or (self.status in _CLOSED_UNPAID and self.evidence.claims_payment)

    @property
    def _received(self) -> Money:
        return self.evidence.confirmed_amount or self.terms.money

    def _may_run_beside(self, terms: PaymentTerms) -> bool:
        """The payer's own transfer may back up a stuck prompt. Two prompts never coexist."""
        if self.terms.payer_starts:
            return not terms.payer_starts and self.first_heard_at is None
        return terms.payer_starts and not self.evidence.claims_payment

    def _note_success(self, answer: StatusAnswer) -> Outcome:
        cases = self._check_receipt(answer.receipt)
        self.evidence = self.evidence.with_answer(answer.amount, answer.receipt)
        self.confirmed_at = self.confirmed_at or answer.answered_at
        if self.status not in _OPEN | _CLOSED_UNPAID or self._has_returned_held_money():
            return Outcome(Disposition.IGNORED, cases + self._check_amount())
        amount = self._confirmed_amount()
        if self.is_open and amount == self.terms.money and not self._is_returning_held_money():
            self._release_held_money()
            settled = self._settle(PaymentStatus.PAID, answer.answered_at)
            return replace(settled, events=settled.events + cases)
        self.paid_but_unsettled = True
        if not self._is_returning_held_money():
            self.held_money = amount
        if self.is_open:
            cases += self._raise_case(FinanceCaseReason.AMOUNT_NOT_CONFIRMED)
        else:
            cases += self._raise_case(FinanceCaseReason.PAID_AFTER_CLOSING)
        if self.status is PaymentStatus.PENDING:
            self._become_unknown(answer.answered_at)
        return Outcome(Disposition.RECORDED, (self._ask() if amount is None else ()) + cases)

    def _note_contradiction(self, now: datetime) -> Outcome:
        """One message says paid, with a receipt, and the answer says no. Whichever is wrong,
        closing it would let the payer be asked twice for one thing."""
        if self.status is PaymentStatus.PENDING:
            self._become_unknown(now)
        case = self._raise_case(FinanceCaseReason.CONTRADICTED)
        return Outcome(Disposition.RECORDED, self._ask() + case)

    def _confirmed_amount(self) -> Money | None:
        """Where we fixed the amount, silence confirms it unless a callback says otherwise."""
        if self.evidence.confirmed_amount is not None:
            return self.evidence.confirmed_amount
        if self.terms.payer_starts or self.evidence.contradicts(self.terms.money):
            return None
        return self.terms.money

    def _check_amount(self) -> Events:
        if not self.evidence.contradicts(self.terms.money):
            return ()
        return self._raise_case(FinanceCaseReason.AMOUNT_NOT_CONFIRMED)

    def _check_receipt(self, receipt: str | None) -> Events:
        if not self.evidence.has_other_receipt(receipt):
            return ()
        return self._raise_case(FinanceCaseReason.RECEIPT_CONFLICT)

    def _refund_started_by(self, idempotency_key: str, money: Money | None) -> UUID | None:
        if idempotency_key == self.terms.idempotency_key:
            raise IdempotencyKeyReusedError("this key belongs to the payment itself")
        for refund_id, line in self.refunds.items():
            if line.idempotency_key == idempotency_key:
                if money is not None and line.money != money:
                    raise IdempotencyKeyReusedError("this key was used for a different refund")
                return refund_id
        return None

    def _start_refund(
        self, refund_id: UUID, money: Money, idempotency_key: str, now: datetime, *, held: bool
    ) -> RefundStart:
        if refund_id in self.refunds or refund_id == self.id:
            raise RefundAlreadyRequestedError("this id is already in use")
        if self.evidence.receipt is None:
            raise ReceiptMissingError("the provider's receipt is not known yet")
        terms = replace(
            self.terms,
            kind=PaymentKind.REFUND,
            direction=Direction.OUT,
            money=money,
            idempotency_key=idempotency_key,
            refund_of=self.id,
        )
        refund = Payment(refund_id, terms, now)
        self.refunds[refund_id] = RefundLine(idempotency_key, money, returns_held_money=held)
        return RefundStart(refund_id, refund)

    def _is_returning_held_money(self) -> bool:
        return any(
            line.returns_held_money and line.state is RefundState.HELD
            for line in self.refunds.values()
        )

    def _has_returned_held_money(self) -> bool:
        return any(
            line.returns_held_money and line.state is RefundState.PAID
            for line in self.refunds.values()
        )

    def _release_held_money(self) -> None:
        self.paid_but_unsettled = False
        self.held_money = None

    def as_refund_state(self) -> RefundState:
        if self.status is PaymentStatus.PAID:
            return RefundState.PAID
        money_may_have_left = self.is_open or self.paid_but_unsettled
        return RefundState.HELD if money_may_have_left else RefundState.RELEASED

    def _refund_total(self, *states: RefundState) -> Money:
        total = Money.zero(self.terms.money.currency)
        for line in self.refunds.values():
            if line.state in states and not line.returns_held_money:
                total = total.plus(line.money)
        return total

    def _require_provider(self, provider: str) -> None:
        if provider != self.terms.provider:
            raise ProviderMismatchError("the message comes from another provider")

    def _require_same_prompt(self, reference: str | None) -> None:
        if None not in (reference, self.prompt_reference) and reference != self.prompt_reference:
            raise ProviderMismatchError("the message is about another prompt")

    def _ask(self) -> Events:
        if self.query_due:
            return ()
        self.query_due = True
        return (StatusQueryDue(self.id),)

    def _raise_case(self, reason: FinanceCaseReason) -> Events:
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
        self.query_due = False
        return Outcome(Disposition.MOVED, (PaymentSettled(self.id, status.value),))


def has_gone_silent(refund: Payment, now: datetime) -> bool:
    """The provider took it and nobody knows how it ended. Then a person looks."""
    sent_at = refund.prompt_sent_at
    is_unknown = refund.status is PaymentStatus.UNKNOWN
    return is_unknown and sent_at is not None and has_passed(sent_at, SILENT_FOR, now)
