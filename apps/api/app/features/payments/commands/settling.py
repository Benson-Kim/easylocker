from collections.abc import Sequence
from uuid import UUID

from app.features.payments.domain.bill import BillStatus, FeeBill
from app.features.payments.domain.charging import flag_double_payments
from app.features.payments.domain.events import (
    FinanceCaseReason,
    FinanceCaseRequired,
    PaymentDomainEvent,
    PaymentSettled,
    StatusQueryDue,
)
from app.features.payments.domain.payment import Payment, PaymentStatus
from app.features.payments.domain.terms import Direction, PaymentSubject, SubjectKind
from app.features.payments.events import FEE_SETTLED, QUERY_DUE
from app.features.payments.ports import Bills, Cases, Payments
from app.shared.ports import AuditRecord, AuditTrail, Outbox, Subject
from app.shared.request_context import RequestContext
from app.shared.scope import Scope

ANSWERED_BY_NOW = (FinanceCaseReason.UNRESOLVED, FinanceCaseReason.CONTRADICTED)
"""Cases that end by themselves once the provider has said how it ended."""


GONE_WITH_THE_MONEY = (
    FinanceCaseReason.AMOUNT_NOT_CONFIRMED,
    FinanceCaseReason.PAID_AFTER_CLOSING,
    FinanceCaseReason.PAID_TWICE,
    FinanceCaseReason.PAID_FOR_NOTHING,
)
"""Cases about money that somebody has to give back or use."""


class HeldBill:
    """A bill under its lock with every payment for it. Whatever changes one of them goes through
    here, so that the bill, the payments and what others hear of it commit together."""

    def __init__(
        self,
        context: RequestContext,
        bills: Bills,
        payments: Payments,
        cases: Cases,
        outbox: Outbox,
        audit: AuditTrail,
        bill: FeeBill,
    ) -> None:
        self._context = context
        self._bills = bills
        self._payments = payments
        self._cases = cases
        self._outbox = outbox
        self._audit = audit
        self.bill = bill
        everything = payments.of(PaymentSubject(SubjectKind.FEE_BILL, bill.id))
        self.payments = [one for one in everything if one.terms.direction is Direction.IN]
        self.refunds = [one for one in everything if one.terms.direction is Direction.OUT]

    def find(self, payment_id: UUID | None) -> Payment | None:
        """A payment or a refund."""
        both = [*self.payments, *self.refunds]
        return next((one for one in both if one.id == payment_id), None)

    def add(self, payment: Payment) -> None:
        self._payments.add(payment, self.bill.seller_id)
        self.payments.append(payment)

    def add_refund(self, refund: Payment, original: Payment) -> None:
        """The amount counts as gone from now on."""
        held = original.refunds[refund.id].returns_held_money
        self._payments.add(refund, self.bill.seller_id, returns_held_money=held)
        self.refunds.append(refund)
        self._payments.save(original)
        self._note("payment.refund_begun", refund, original_id=str(original.id))

    def saved(self, payment: Payment, events: Sequence[PaymentDomainEvent]) -> None:
        """Stores the payment and does what follows from the events."""
        waiting = [*events, *self._take_late_money(payment, events)]
        self._payments.save(payment)
        for event in waiting:
            if isinstance(event, StatusQueryDue):
                self._outbox.enqueue(
                    QUERY_DUE,
                    {},
                    subject=Subject("payment", payment.id),
                    available_at=payment.next_query_at,
                )
            elif isinstance(event, FinanceCaseRequired):
                self._open_case(payment, event.reason)
            elif isinstance(event, PaymentSettled):
                self._settled(payment)

    def _take_late_money(
        self, payment: Payment, events: Sequence[PaymentDomainEvent]
    ) -> Sequence[PaymentDomainEvent]:
        """A prompt we had given up was paid after all. When the bill still waits for exactly this
        money, nobody has to decide anything."""
        reasons = {event.reason for event in events if isinstance(event, FinanceCaseRequired)}
        others = [other for other in self.payments if other.id != payment.id]
        fits = (
            FinanceCaseReason.PAID_AFTER_CLOSING in reasons
            and payment.held_money == payment.terms.money
            and self.bill.status is not BillStatus.PAID
            and not any(other.is_underway or other.holds_paid_charge for other in others)
        )
        return payment.accept_held_money(self._context.now()).events if fits else ()

    def _open_case(self, payment: Payment, reason: FinanceCaseReason) -> None:
        if reason is FinanceCaseReason.PAID_AFTER_CLOSING and payment.holds_paid_charge:
            return
        self._cases.open(payment.id, reason, self._context.now())
        self._note("payment.needs_finance", payment, reason=reason.value)

    def _settled(self, payment: Payment) -> None:
        self._cases.close(payment.id, ANSWERED_BY_NOW, self._context.now())
        self._note("payment.settled", payment, because=_name(payment.failed_because))
        if payment.terms.direction is Direction.OUT:
            self._refund_settled(payment)
            return
        if payment.status is not PaymentStatus.PAID:
            return
        if self.bill.status is BillStatus.PAID:
            self._flag_doubles()
        elif self._bills.are_free(self.bill):
            self.bill.pay(payment.id, self._context.now())
            self._bills.save(self.bill)
            for parcel_id in self.bill.parcel_ids:
                self._outbox.enqueue(
                    FEE_SETTLED,
                    {"payment_id": str(payment.id)},
                    subject=Subject("parcel", parcel_id),
                )
        else:
            self._raise(payment, payment.note_paid_for_nothing())

    def _refund_settled(self, refund: Payment) -> None:
        original = self.find(refund.terms.refund_of)
        if original is None:
            return
        events = original.note_refund(refund).events
        self._raise(original, events)
        is_gone = (
            original.status is PaymentStatus.REFUNDED
            or original.refunds[refund.id].returns_held_money
        )
        if refund.status is PaymentStatus.PAID and is_gone:
            self._cases.close(original.id, GONE_WITH_THE_MONEY, self._context.now())

    def _flag_doubles(self) -> None:
        by_id = {payment.id: payment for payment in self.payments}
        for event in flag_double_payments(self.payments):
            if isinstance(event, FinanceCaseRequired):
                self._raise(by_id[event.payment_id], (event,))

    def _raise(self, payment: Payment, events: Sequence[PaymentDomainEvent]) -> None:
        self._payments.save(payment)
        for event in events:
            if isinstance(event, FinanceCaseRequired):
                self._open_case(payment, event.reason)

    def _note(self, action: str, payment: Payment, **facts: str | None) -> None:
        known = {"status": payment.status.value, "bill_id": str(self.bill.id), **facts}
        self._audit.record(AuditRecord(action, Subject("payment", payment.id), known))


class Settling:
    def __init__(
        self,
        context: RequestContext,
        bills: Bills,
        payments: Payments,
        cases: Cases,
        outbox: Outbox,
        audit: AuditTrail,
    ) -> None:
        self._context = context
        self._bills = bills
        self._payments = payments
        self._cases = cases
        self._outbox = outbox
        self._audit = audit

    def hold(self, subject: PaymentSubject | None) -> HeldBill | None:
        """The bill is always locked before its payments."""
        if subject is None or subject.kind is not SubjectKind.FEE_BILL:
            return None
        bill = self._bills.lock(subject.id, Scope.all_organisations())
        if bill is None:
            return None
        return HeldBill(
            self._context,
            self._bills,
            self._payments,
            self._cases,
            self._outbox,
            self._audit,
            bill,
        )


def _name(because: object) -> str | None:
    return str(getattr(because, "value", None)) if because is not None else None
