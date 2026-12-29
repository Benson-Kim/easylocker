import random
from collections.abc import Callable
from dataclasses import replace
from datetime import datetime
from uuid import UUID, uuid4

from app.features.payments.commands.settling import HeldBill, Settling
from app.features.payments.domain.money import Money
from app.features.payments.domain.payment import Payment
from app.features.payments.domain.provider import StatusAnswer, Verdict
from app.features.payments.ports import PaymentRules, Payments, StatusQuery
from app.shared.request_context import RequestContext


class Checking:
    """Asks the provider how a payment ended. Only an answer to a question of ours settles one."""

    def __init__(
        self,
        context: RequestContext,
        settling: Settling,
        payments: Payments,
        rules: PaymentRules,
        share: Callable[[], float] = random.random,
    ) -> None:
        self._context = context
        self._settling = settling
        self._payments = payments
        self._rules = rules
        self._share = share

    def begin(self, payment_id: UUID) -> StatusQuery | None:
        """None when it is settled, or when it is too early to ask again."""
        found = self._hold(payment_id)
        if found is None:
            return None
        held, payment = found
        now, budget, query_id = (
            self._context.now(),
            self._rules.at(self._context.now()).budget,
            uuid4(),
        )
        provider = payment.terms.provider
        recent = self._payments.recent_queries(provider, now - budget.provider_window)
        start = payment.begin_query(query_id, now, recent, budget, self._share())
        if start.decision.allowed or start.events:
            held.saved(payment, start.events)
        return _query(payment, held, query_id) if start.decision.allowed else None

    def finish(self, answer: StatusAnswer) -> None:
        """A receipt that already counts for another payment pays nothing twice."""
        found = self._hold(answer.payment_id)
        if found is None:
            return
        held, payment = found
        if answer.receipt in _receipts(held, besides=payment.id):
            answer = replace(
                answer, verdict=Verdict.UNDECIDED, amount=None, receipt=None, denies_report=False
            )
        held.saved(payment, payment.apply_status_answer(answer).events)

    def listed(self, payment_id: UUID, money: Money, receipt: str) -> None:
        """The sweep asked for everything at once and found the money of this payment."""
        found = self._hold(payment_id)
        if found is None:
            return
        held, payment = found
        if payment.evidence.confirmed_receipt is None:
            outcome = payment.apply_listed(uuid4(), money, receipt, self._context.now())
            held.saved(payment, outcome.events)

    def watch(self, payment_id: UUID) -> bool:
        """What time alone changes. False when that is nothing."""
        found = self._hold(payment_id)
        if found is None:
            return False
        held, payment = found
        now, times = self._context.now(), self._rules.at(self._context.now())
        before = (payment.status, payment.cases_raised)
        events = payment.stop_waiting(now, times.callback_wait).events
        events += payment.check_unknown_deadline(now, times.unknown_deadline).events
        if before == (payment.status, payment.cases_raised):
            return False
        held.saved(payment, events)
        return True

    def _hold(self, payment_id: UUID) -> tuple[HeldBill, Payment] | None:
        held = self._settling.hold(self._payments.subject_of(payment_id))
        if held is None:
            return None
        payment = next((one for one in held.payments if one.id == payment_id), None)
        return (held, payment) if payment else None


def _receipts(held: HeldBill, besides: UUID) -> frozenset[str]:
    return frozenset(
        receipt
        for one in held.payments
        if one.id != besides
        for receipt in (one.evidence.reported_receipt, one.evidence.confirmed_receipt)
        if receipt is not None
    )


def _query(payment: Payment, held: HeldBill, query_id: UUID) -> StatusQuery:
    terms = payment.terms
    since: datetime = payment.prompt_sent_at or payment.created_at
    return StatusQuery(
        query_id=query_id,
        payment_id=payment.id,
        idempotency_key=terms.idempotency_key,
        direction=terms.direction,
        method=terms.method,
        prompt_reference=payment.prompt_reference,
        receipt=payment.evidence.receipt,
        account_reference=terms.account_reference,
        money=terms.money,
        begun_at=since,
        not_receipts=_receipts(held, besides=payment.id),
    )
