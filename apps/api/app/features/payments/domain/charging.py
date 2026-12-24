from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from app.features.payments.domain.errors import IdempotencyKeyReusedError, InvalidPaymentError
from app.features.payments.domain.events import PaymentRequested
from app.features.payments.domain.payment import Direction, Payment, PaymentTerms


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
            payment.ensure_allows_another_charge(terms.kind)
    return Charge(Payment(payment_id, terms, now), (PaymentRequested(payment_id),))
