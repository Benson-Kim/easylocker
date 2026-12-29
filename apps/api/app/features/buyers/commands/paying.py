from uuid import UUID

from app.features.buyers.commands.refusals import (
    not_to_be_paid_now,
    nothing_to_pay,
    said_often_enough,
)
from app.features.buyers.domain.payment import NOT_PAID, PaymentPage, when_to_pay
from app.features.buyers.ports import WhatBuyersSee, WhatTheyPay


class Paying:
    """The recipient says that they paid the seller. It is only their word: it releases nothing,
    and the seller is asked as if they had told whoever has the parcel."""

    def __init__(self, seen: WhatBuyersSee, payments: WhatTheyPay) -> None:
        self._seen = seen
        self._payments = payments

    def page(self, parcel_id: UUID, *, holds_the_phone: bool = False) -> PaymentPage:
        parcel, payment = self._seen.parcel(parcel_id), self._payments.of(parcel_id)
        if payment is None:
            raise nothing_to_pay()
        when = when_to_pay(
            parcel.status,
            at_a_place=parcel.place is not None,
            goes_back=parcel.goes_back,
            is_in_doubt=parcel.is_in_doubt,
        )
        return PaymentPage(payment, when, parcel.is_discreet and not holds_the_phone)

    def say_paid(self, parcel_id: UUID) -> None:
        """Said again while the seller has not answered, it changes nothing."""
        self._payments.lock(parcel_id)
        page = self.page(parcel_id)
        if page.payment.status not in NOT_PAID:
            return
        if page.when != "now":
            raise not_to_be_paid_now()
        if not page.may_say_paid:
            raise said_often_enough()
        self._payments.say_paid(parcel_id)
