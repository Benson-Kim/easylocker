"""Joins parcels to what is owed for them. The platform's own fee has no payment behind it yet."""

from collections.abc import Collection, Mapping, Sequence
from uuid import UUID

from sqlalchemy.orm import Session

from app.features.identity.queries import holders_of
from app.features.identity.wiring import phone_of, signed_in_recently, tell_till_changed
from app.features.parcels.domain.facts import PaymentFacts, PayOnDeliveryStatus
from app.features.parcels.domain.record import ParcelRecord
from app.features.pay_on_delivery.queries import has_till, payments_of, till_of
from app.features.pay_on_delivery.wiring import expecting
from app.shared.access import Permission
from app.shared.money import Money
from app.shared.secret import Secret
from app.shared.uow import UnitOfWork


class KnownPayments:
    """Nothing collects the platform fee yet. A parcel that is past BOOKED had it confirmed when
    it left that state, and until then it is owed, unless there is none. What is paid on delivery
    is what the seller said about it. Whoever changes that holds the parcel's lock, as the caller
    does here."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def facts_for(self, record: ParcelRecord) -> PaymentFacts:
        settled = record.status != "BOOKED" or record.price.platform_fee.is_zero
        parcel_id = UUID(record.id)
        due = not record.expected_on_delivery.is_zero
        found = payments_of(self._session, [parcel_id]).get(parcel_id) if due else None
        return PaymentFacts(
            settled,
            release_fee_outstanding=False,
            pay_on_delivery=found.status.value if found else None,
            answer_overdue=found is not None and found.answer_overdue,
            claimed_before=found is not None and found.claimed_before,
        )


class PaymentsOnDelivery:
    """The booking's side."""

    def __init__(self, uow: UnitOfWork) -> None:
        self._uow = uow

    def payee_of(self, seller_id: UUID) -> str | None:
        return till_of(self._uow.session, seller_id)

    def expect(self, record: ParcelRecord, payee: str) -> None:
        amount = record.expected_on_delivery
        expecting(self._uow).expect(
            UUID(record.id),
            UUID(record.seller_organisation_id),
            Money(amount.amount, amount.currency),
            payee,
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
        return has_till(self._session, seller_id)


class AdministratorsOfSellers:
    def __init__(self, uow: UnitOfWork) -> None:
        self._uow = uow

    def signed_in_recently(self, token: Secret) -> bool:
        return signed_in_recently(self._uow, token)

    def tell_till_changed(self, seller_id: UUID) -> None:
        tell_till_changed(self._uow, seller_id)


class AnswerersOfSellers:
    def __init__(self, uow: UnitOfWork) -> None:
        self._uow = uow

    def of(self, seller_id: UUID) -> Sequence[UUID]:
        return holders_of(self._uow.session, seller_id, Permission.PAY_ON_DELIVERY_ANSWER)

    def phone_of(self, seller_id: UUID, person_id: UUID) -> Secret | None:
        return phone_of(self._uow, person_id) if person_id in self.of(seller_id) else None
