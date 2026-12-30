from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from datetime import timedelta
from uuid import UUID, uuid4

from app.features.payments.commands import refusals
from app.features.payments.domain.errors import RefundSettledError, SamePersonError
from app.features.payments.domain.events import (
    FinanceCaseReason,
    FinanceCaseRequired,
    PaymentDomainEvent,
)
from app.features.payments.domain.money import Money
from app.features.payments.domain.payment import Payment, PaymentStatus, has_gone_silent
from app.features.payments.domain.payout import NumberStanding, PayoutNumber, PayoutOrder
from app.features.payments.domain.provider import PromptReply, ProviderEvent, Verdict
from app.features.payments.domain.refund import RefundStanding, RefundWay
from app.features.payments.domain.terms import (
    Direction,
    PaymentKind,
    PaymentMethod,
    PaymentSubject,
    PaymentTerms,
    SubjectKind,
)
from app.features.payments.events import PAYOUT_DUE
from app.features.payments.policy import PaymentPolicy
from app.features.payments.ports import (
    GOODS,
    Cases,
    ClaimsToPay,
    PayableClaim,
    PaymentRules,
    Payments,
    PayoutNumbers,
    PayoutOrders,
    PayoutRequest,
    PayoutRules,
    RefundOrders,
)
from app.shared.fresh import require_fresh_sign_in
from app.shared.ports import AuditRecord, AuditTrail, Outbox, Subject
from app.shared.request_context import RequestContext
from app.shared.uninvolved import Uninvolved

JUST_NOW = timedelta(minutes=15)


@dataclass(frozen=True)
class SentByHand:
    order_id: UUID
    receipt: str = field(repr=False)


class PayingOut:
    """The part without a person. Claims say what is owed and hear when it is paid. Nothing here
    decides anything."""

    def __init__(
        self,
        context: RequestContext,
        payments: Payments,
        numbers: PayoutNumbers,
        orders: PayoutOrders,
        claims: ClaimsToPay,
        cases: Cases,
        rules: PaymentRules,
        outbox: Outbox,
        audit: AuditTrail,
    ) -> None:
        self._context = context
        self._payments = payments
        self._numbers = numbers
        self._orders = orders
        self._claims = claims
        self._cases = cases
        self._rules = rules
        self._outbox = outbox
        self._audit = audit

    def begin(self, order: PayoutOrder, number: PayoutNumber, provider: str) -> None:
        terms = PaymentTerms(
            subject=PaymentSubject(SubjectKind.CLAIM, order.claim_id),
            kind=PaymentKind.COMPENSATION,
            direction=Direction.OUT,
            money=order.money,
            method=PaymentMethod.MPESA_PAYOUT,
            provider=provider,
            idempotency_key=f"payout:{order.id}",
            payee_phone=number.phone,
        )
        self._payments.add(Payment(order.id, terms, order.created_at), order.seller_id)
        self._orders.add(order)
        self.note("payout.begun", order)
        self.send_if_due(order)

    def send_if_due(self, order: PayoutOrder) -> None:
        if order.standing is RefundStanding.DUE and order.way is RefundWay.PROVIDER:
            self._outbox.enqueue(PAYOUT_DUE, {}, subject=Subject("payment", order.id))

    def begin_sending(self, order_id: UUID) -> PayoutRequest | None:
        """Asks the claim once more: it can have been objected to since. None when nothing is to be
        sent, or when it was sent before."""
        found = self._find(order_id)
        if found is None:
            return None
        payment, order = found
        is_ready = order.standing is RefundStanding.DUE and order.way is RefundWay.PROVIDER
        if not is_ready or payment.prompt_sent_at or not payment.is_open:
            return None
        now = self._context.now()
        if not is_still_owed(self._claims.payable(order.claim_id), order):
            self._payments_saved(payment, payment.withdraw_refund(now).events)
            order.fail(now)
            self._orders.save(order)
            self.note("payout.not_owed_any_more", order)
            return None
        payment.begin_prompt(now)
        payment.prompt_reference = str(order.id)
        self._payments_saved(payment, ())
        phone = payment.terms.payee_phone or ""
        return PayoutRequest(order.id, str(order.id), order.money, phone)

    def finish_sending(self, order_id: UUID, reply: PromptReply) -> None:
        found = self._find(order_id)
        if found is None:
            return
        payment, order = found
        if not payment.is_open:
            return
        outcome = payment.note_prompt_reply(reply, self._context.now(), is_our_reference=True)
        self._payments_saved(payment, outcome.events)
        self._follow(payment, order)

    def result_came(self, event: ProviderEvent) -> bool:
        payment_id = self._payments.with_prompt(event.provider, event.prompt_reference)
        found = self._find(payment_id) if payment_id else None
        self._payments.store_event(found[0].id if found else None, event, None)
        if found is None:
            return False
        payment, order = found
        if event.event_id in payment.seen_event_ids:
            return True
        self._payments_saved(payment, payment.apply_refund_result(uuid4(), event).events)
        if event.verdict is Verdict.UNDECIDED:
            self._cases.open(payment.id, FinanceCaseReason.UNRESOLVED, self._context.now())
        self._follow(payment, order)
        return True

    def watch(self, order_id: UUID) -> bool:
        """What time alone changes."""
        found = self._find(order_id)
        if found is None:
            return False
        payment, now = found[0], self._context.now()
        times = self._rules.at(now)
        before = (payment.status, payment.cases_raised)
        events = payment.stop_waiting(now, times.callback_wait).events
        events += payment.check_unknown_deadline(now, times.unknown_deadline).events
        if before == (payment.status, payment.cases_raised):
            return False
        self._payments_saved(payment, events)
        return True

    def paid(self, payment: Payment, order: PayoutOrder, receipt: str, by: UUID | None) -> None:
        """The money has left. So the claim is told, whatever happened to it meanwhile."""
        now = self._context.now()
        order.returned(receipt, by, now)
        self._orders.save(order)
        self._cases.close(payment.id, (FinanceCaseReason.UNRESOLVED,), now)
        self.note("payout.paid", order)
        self._claims.paid(order.claim_id, GOODS, receipt, now)

    def note(self, action: str, order: PayoutOrder) -> None:
        facts = {
            "claim_id": str(order.claim_id),
            "way": order.way.value,
            "standing": order.standing.value,
            "amount": str(order.money.amount),
            "payout_number_id": str(order.number_id),
        }
        self._audit.record(AuditRecord(action, Subject("payout_order", order.id), facts))

    def save_payment(self, payment: Payment, events: Sequence[PaymentDomainEvent]) -> None:
        self._payments_saved(payment, events)

    def _payments_saved(self, payment: Payment, events: Sequence[PaymentDomainEvent]) -> None:
        self._payments.save(payment)
        for event in events:
            if isinstance(event, FinanceCaseRequired):
                self._cases.open(payment.id, event.reason, self._context.now())

    def _follow(self, payment: Payment, order: PayoutOrder) -> None:
        """What the provider refused can be asked for again: the claim is still owed."""
        if order.standing is not RefundStanding.DUE or payment.is_open:
            return
        receipt = payment.evidence.receipt
        if payment.status is PaymentStatus.PAID and receipt is not None:
            self.paid(payment, order, receipt, None)
        elif payment.status is not PaymentStatus.PAID:
            order.fail(self._context.now())
            self._orders.save(order)
            self.note("payout.refused_by_provider", order)

    def _find(self, order_id: UUID | None) -> tuple[Payment, PayoutOrder] | None:
        payment = self._payments.lock(order_id) if order_id else None
        order = self._orders.lock(payment.id) if payment else None
        return (payment, order) if payment and order else None


class PayoutDesk:
    """A person pays what others decided. They are none of those, and they never choose the
    number."""

    def __init__(
        self,
        context: RequestContext,
        policy: PaymentPolicy,
        paying: PayingOut,
        payments: Payments,
        numbers: PayoutNumbers,
        orders: PayoutOrders,
        refunds: RefundOrders,
        claims: ClaimsToPay,
        rules: PayoutRules,
        uninvolved: Uninvolved,
        provider: str,
        can_send: Callable[[Money], bool],
    ) -> None:
        self._context = context
        self._policy = policy
        self._paying = paying
        self._payments = payments
        self._numbers = numbers
        self._orders = orders
        self._refunds = refunds
        self._claims = claims
        self._rules = rules
        self._uninvolved = uninvolved
        self._provider = provider
        self._can_send = can_send

    def permit(self) -> None:
        self._policy.pay_out(self._context.actor)

    def ask(self, claim_id: UUID) -> PayoutOrder:
        self.permit()
        require_fresh_sign_in(self._context, JUST_NOW)
        self._orders.hold_claim(claim_id)
        claim = self._claims.payable(claim_id)
        amount = claim.left.get(GOODS) if claim else None
        if claim is None or amount is None or self._orders.is_paying(claim_id):
            raise refusals.nothing_to_pay()
        self._require_other_person(claim)
        number, now = self._numbers.current(claim.seller_id), self._context.now()
        if number is None:
            raise refusals.no_payout_number()
        wait = self._rules.payout_number_wait(now)
        standing = number.standing(claim.opened_at, wait, now)
        if standing is NumberStanding.TOO_NEW:
            raise refusals.payout_number_too_new(number.usable_from(wait))
        money = Money(amount, claim.currency)
        order = PayoutOrder(
            uuid4(),
            claim_id,
            claim.parcel_id,
            claim.seller_id,
            number.id,
            money,
            RefundWay.PROVIDER if self._can_send(money) else RefundWay.BY_HAND,
            now,
            asked_by=self._context.actor.id,
        )
        if standing is NumberStanding.CHANGED_SINCE:
            order.ask_a_second_person()
        self._paying.begin(order, number, self._provider)
        return order

    def approve(self, order_id: UUID) -> None:
        """Somebody called the seller on a number that was known before, and it is theirs."""
        _, order = self._of_order(order_id)
        self._require_still_owed(order)
        try:
            order.approve(self._person(), self._context.now())
        except SamePersonError:
            raise refusals.somebody_else_agrees() from None
        except RefundSettledError:
            raise refusals.already_settled() from None
        self._orders.save(order)
        self._paying.note("payout.approved", order)
        self._paying.send_if_due(order)

    def decline(self, order_id: UUID) -> None:
        """Also for one by hand that nobody has sent."""
        payment, order = self._of_order(order_id)
        now = self._context.now()
        try:
            order.decline(self._person(), now)
        except RefundSettledError:
            raise refusals.already_settled() from None
        self._orders.save(order)
        self._paying.save_payment(payment, payment.withdraw_refund(now).events)
        self._paying.note("payout.declined", order)

    def sent(self, command: SentByHand) -> None:
        """Somebody sent it in the provider's portal, or found there what became of it. It is
        written down even when the claim was objected to meanwhile: the money is gone."""
        payment, order = self._of_order(command.order_id)
        now = self._context.now()
        is_sent = order.standing is RefundStanding.DUE and order.way is RefundWay.PROVIDER
        if is_sent and not has_gone_silent(payment, now):
            raise refusals.provider_returns_it()
        if order.standing is RefundStanding.WAITS_FOR_SECOND:
            raise refusals.second_person_first()
        if order.standing is not RefundStanding.DUE:
            raise refusals.already_settled()
        if self._refunds.is_receipt_known(command.receipt):
            raise refusals.receipt_of_something_else()
        done = payment.note_returned_by_hand(command.receipt, now)
        self._paying.save_payment(payment, done.events)
        self._paying.paid(payment, order, command.receipt, self._person())

    def _require_still_owed(self, order: PayoutOrder) -> None:
        if not is_still_owed(self._claims.payable(order.claim_id), order):
            raise refusals.nothing_to_pay()

    def _of_order(self, order_id: UUID) -> tuple[Payment, PayoutOrder]:
        self.permit()
        payment = self._payments.lock(order_id)
        order = self._orders.lock(order_id) if payment else None
        if payment is None or order is None:
            raise refusals.not_found()
        claim = self._claims.payable(order.claim_id)
        if claim is not None:
            self._require_other_person(claim)
        self._uninvolved.require(Subject("parcel", order.parcel_id), self._context.actor.id)
        return payment, order

    def _require_other_person(self, claim: PayableClaim) -> None:
        if self._person() in claim.deciders:
            raise refusals.who_decided_does_not_pay()
        self._uninvolved.require(Subject("parcel", claim.parcel_id), self._context.actor.id)

    def _person(self) -> UUID:
        person = self._context.actor.id
        if person is None:
            raise refusals.not_found()
        return person


def is_still_owed(claim: PayableClaim | None, order: PayoutOrder) -> bool:
    if claim is None or claim.currency != order.money.currency:
        return False
    return claim.left.get(GOODS) == order.money.amount
