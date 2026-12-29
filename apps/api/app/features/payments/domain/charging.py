from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from uuid import UUID, uuid4

from app.features.payments.domain.bill import FeeBill
from app.features.payments.domain.errors import IdempotencyKeyReusedError, InvalidPaymentError
from app.features.payments.domain.events import PaymentDomainEvent, PaymentRequested
from app.features.payments.domain.payment import Payment
from app.features.payments.domain.terms import (
    Direction,
    PaymentKind,
    PaymentMethod,
    PaymentSubject,
    PaymentTerms,
    SubjectKind,
)


@dataclass(frozen=True)
class Charge:
    payment: Payment
    events: tuple[PaymentRequested, ...] = ()

    @property
    def is_new(self) -> bool:
        return bool(self.events)


def open_charge(
    payment_id: UUID, terms: PaymentTerms, now: datetime, earlier: Sequence[Payment]
) -> Charge:
    """Start collecting money, or return the payment this key already started.

    `earlier` is every payment of the subject plus any holding this key, read under a lock on the
    subject. Send a prompt only when the charge is new.
    """
    if terms.direction is not Direction.IN:
        raise InvalidPaymentError("a refund is requested on the payment it returns")
    for payment in earlier:
        if payment.terms.idempotency_key == terms.idempotency_key:
            if payment.terms != terms:
                raise IdempotencyKeyReusedError("this key was used for a different payment")
            return Charge(payment)
    for payment in earlier:
        if payment.terms.subject == terms.subject and payment.terms.direction is Direction.IN:
            payment.ensure_allows_another_charge(terms)
    return Charge(Payment(payment_id, terms, now), (PaymentRequested(payment_id),))


def note_transfer(payment_id: UUID, terms: PaymentTerms, now: datetime) -> Payment:
    """Money that the payer sent by themselves, as its provider told us. It has moved, so nothing
    about the subject can refuse it. The provider still has to confirm it."""
    if not terms.payer_starts:
        raise InvalidPaymentError("only a payer's own transfer comes without being asked for")
    return Payment(payment_id, terms, now)


def transfer_for(bill: FeeBill, provider: str, receipt: str, now: datetime) -> Payment:
    """The same receipt can first be named for one bill and turn out to be for another."""
    terms = PaymentTerms(
        subject=PaymentSubject(SubjectKind.FEE_BILL, bill.id),
        kind=PaymentKind.CARRIAGE,
        direction=Direction.IN,
        money=bill.total,
        method=PaymentMethod.MPESA_PAYBILL,
        provider=provider,
        idempotency_key=f"transfer:{provider}:{receipt}:{bill.reference}",
        account_reference=bill.reference,
    )
    return note_transfer(uuid4(), terms, now)


def flag_double_payments(payments: Sequence[Payment]) -> tuple[PaymentDomainEvent, ...]:
    """Run after any payment of a subject becomes paid, with every payment of that subject.

    A prompt and the payer's own transfer can both succeed. The first settled one counts.
    """
    covered: set[tuple[object, object]] = set()
    events: tuple[PaymentDomainEvent, ...] = ()
    paid = [payment for payment in payments if payment.holds_paid_charge]
    for payment in sorted(paid, key=lambda each: each.settled_at or each.created_at):
        charge = (payment.terms.subject, payment.terms.kind)
        if charge in covered:
            events += payment.note_paid_twice()
        covered.add(charge)
    return events
