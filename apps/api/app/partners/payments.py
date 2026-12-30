"""Joins parcels to what is owed for them."""

from collections.abc import Collection, Mapping, Sequence
from uuid import UUID

from sqlalchemy.orm import Session

from app.features.identity.queries import holders_of, organisation_names
from app.features.identity.wiring import (
    phone_of,
    signed_in_recently,
    tell_payout_number_changed,
    tell_till_changed,
)
from app.features.parcels.domain.facts import FeeSettlement, PaymentFacts, PayOnDeliveryStatus
from app.features.parcels.domain.money import Money as ParcelMoney
from app.features.parcels.domain.record import ParcelRecord
from app.features.parcels.wiring import hold_parcel
from app.features.pay_on_delivery.queries import has_payee, payee_of, payments_of
from app.features.pay_on_delivery.wiring import expecting
from app.features.payments.queries import is_fee_paid, paid_for
from app.shared.access import Permission
from app.shared.money import Money
from app.shared.secret import Secret
from app.shared.uow import UnitOfWork


class KnownPayments:
    """A parcel that is past BOOKED had our fee confirmed when it left that state. Until then it is
    owed, unless there is none or its payment was confirmed a moment ago. What is paid on delivery
    is what the seller said about it. Whoever changes that holds the parcel's lock, as the caller
    does here."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def facts_for(self, record: ParcelRecord) -> PaymentFacts:
        parcel_id = UUID(record.id)
        settled = (
            record.status != "BOOKED"
            or record.price.owed.is_zero
            or is_fee_paid(self._session, parcel_id)
        )
        due = not record.expected_on_delivery.is_zero
        found = payments_of(self._session, [parcel_id]).get(parcel_id) if due else None
        return PaymentFacts(
            settled,
            release_fee_outstanding=False,
            pay_on_delivery=found.status.value if found else None,
            answer_overdue=found is not None and found.answer_overdue,
            claimed_before=found is not None and found.claimed_before,
        )


def confirm_fee(uow: UnitOfWork, parcel_id: UUID, payment_id: UUID) -> bool:
    paid, parcel = paid_for(uow.session, parcel_id, payment_id), hold_parcel(uow, parcel_id)
    if paid is None or parcel is None:
        return False
    amount = ParcelMoney(*paid)
    return parcel.confirm_fee(FeeSettlement("PAYMENT", str(payment_id), amount))


class PaymentsOnDelivery:
    """The booking's side."""

    def __init__(self, uow: UnitOfWork) -> None:
        self._uow = uow

    def has_payee(self, seller_id: UUID) -> bool:
        return has_payee(self._uow.session, seller_id)

    def expect(self, record: ParcelRecord) -> None:
        amount, seller_id = record.expected_on_delivery, UUID(record.seller_organisation_id)
        expecting(self._uow).expect(
            UUID(record.id),
            seller_id,
            Money(amount.amount, amount.currency),
            payee_of(self._uow.session, seller_id),
        )


class StandingOfPayments:
    """What the seller's screens show, and what is asked before a parcel goes back."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def of(self, parcel_ids: Collection[UUID]) -> Mapping[UUID, PayOnDeliveryStatus]:
        found = payments_of(self._session, parcel_ids)
        return {parcel_id: payment.status.value for parcel_id, payment in found.items()}

    def waits_for_answer(self, parcel_id: UUID) -> bool:
        found = payments_of(self._session, [parcel_id]).get(parcel_id)
        return found is not None and found.waits_for_answer

    def was_received(self, parcel_id: UUID) -> bool:
        found = payments_of(self._session, [parcel_id]).get(parcel_id)
        return found is not None and found.was_received

    def is_available(self, seller_id: UUID) -> bool:
        return has_payee(self._session, seller_id)


class AdministratorsOfSellers:
    def __init__(self, uow: UnitOfWork) -> None:
        self._uow = uow

    def signed_in_recently(self, token: Secret) -> bool:
        return signed_in_recently(self._uow, token)

    def tell_till_changed(self, seller_id: UUID) -> None:
        tell_till_changed(self._uow, seller_id)

    def tell_payout_number_changed(self, seller_id: UUID) -> None:
        tell_payout_number_changed(self._uow, seller_id)


class AnswerersOfSellers:
    def __init__(self, uow: UnitOfWork) -> None:
        self._uow = uow

    def of(self, seller_id: UUID) -> Sequence[UUID]:
        return holders_of(self._uow.session, seller_id, Permission.PAY_ON_DELIVERY_ANSWER)

    def phone_of(self, seller_id: UUID, person_id: UUID) -> Secret | None:
        return phone_of(self._uow, person_id) if person_id in self.of(seller_id) else None


def seller_names(session: Session, sellers: Collection[UUID]) -> Mapping[UUID, str]:
    return organisation_names(session, sellers)
