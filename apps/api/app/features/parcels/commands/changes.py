from dataclasses import dataclass, field
from uuid import UUID

from app.features.parcels.commands import refusals
from app.features.parcels.commands.journal import ParcelJournal
from app.features.parcels.commands.loading import load_at_version
from app.features.parcels.commands.recipients import PhoneEntry
from app.features.parcels.commands.refusals import telling_the_person
from app.features.parcels.domain.facts import CancelReason, StaffReason, VisitRules
from app.features.parcels.domain.parcel import Parcel
from app.features.parcels.domain.record import ParcelRecord
from app.features.parcels.domain.return_request import ReturnGrounds
from app.features.parcels.domain.transitions import ALLOWED_STATES
from app.features.parcels.domain.values import ConfirmedPhone
from app.features.parcels.policy import ParcelPolicy
from app.features.parcels.ports import (
    KeepsNumbers,
    Locations,
    ParcelRepository,
    PaymentStandings,
    ReturnLegs,
    ReturnNotPricedError,
)
from app.shared.ports import Subject
from app.shared.request_context import RequestContext
from app.shared.uninvolved import Uninvolved


@dataclass(frozen=True)
class CancelParcel:
    parcel_id: UUID
    version: int
    reason: CancelReason
    note: str = field(default="", repr=False)
    will_pay_back: bool = False


@dataclass(frozen=True)
class CorrectPhone:
    parcel_id: UUID
    version: int
    phone: PhoneEntry


@dataclass(frozen=True)
class RequestReturn:
    """staff_reason is why our own staff ask, and only they give one."""

    parcel_id: UUID
    version: int
    will_pay_back: bool = False
    staff_reason: StaffReason | None = None


class CancelParcelHandler:
    """The space it held is given back by a consumer of the announcement."""

    def __init__(
        self,
        context: RequestContext,
        policy: ParcelPolicy,
        parcels: ParcelRepository,
        payments: PaymentStandings,
        journal: ParcelJournal,
        uninvolved: Uninvolved,
    ) -> None:
        self._context = context
        self._policy = policy
        self._parcels = parcels
        self._payments = payments
        self._journal = journal
        self._uninvolved = uninvolved

    def permit(self, parcel_id: UUID) -> None:
        if not self._parcels.is_owned(self._policy.cancel(self._context.actor), parcel_id):
            raise refusals.parcel_not_found()

    def handle(self, command: CancelParcel) -> Parcel:
        scope = self._policy.cancel(self._context.actor)
        parcel = load_at_version(self._parcels, scope, command.parcel_id, command.version)
        if scope.organisation_id is not None:
            _require_honest_seller(self._payments, parcel, will_pay_back=command.will_pay_back)
        else:
            self._uninvolved.require(Subject("parcel", command.parcel_id), self._context.actor.id)
        with telling_the_person():
            parcel.cancel(command.reason, self._context.now(), command.note)
        self._parcels.save(parcel)
        self._journal.record("parcel.cancelled", parcel)
        return parcel


class CorrectPhoneHandler:
    """The seller typed it wrong, and still has the parcel. Afterwards it takes more people."""

    def __init__(
        self,
        context: RequestContext,
        policy: ParcelPolicy,
        parcels: ParcelRepository,
        journal: ParcelJournal,
        numbers: KeepsNumbers,
        *,
        country: str,
    ) -> None:
        self._context = context
        self._policy = policy
        self._parcels = parcels
        self._journal = journal
        self._numbers = numbers
        self._country = country

    def permit(self, parcel_id: UUID) -> None:
        if not self._parcels.is_owned(self._policy.book(self._context.actor), parcel_id):
            raise refusals.parcel_not_found()

    def handle(self, command: CorrectPhone) -> Parcel:
        scope = self._policy.book(self._context.actor)
        parcel = load_at_version(self._parcels, scope, command.parcel_id, command.version)
        if parcel.status not in ALLOWED_STATES["correct_recipient_phone"]:
            raise refusals.parcel_has_left()
        with telling_the_person():
            phone = ConfirmedPhone.from_entries(
                command.phone.number, command.phone.confirmation, self._country
            )
            before = parcel.record.recipient.phone
            if phone == before:
                return parcel
            parcel.correct_recipient_phone(phone, self._context.now())
        self._parcels.save(parcel)
        self._journal.record("parcel.recipient_phone_corrected", parcel)
        seller_id = UUID(parcel.record.seller_organisation_id)
        self._numbers.corrected_alone(command.parcel_id, seller_id, before.e164, phone.e164)
        return parcel


class RequestReturnHandler:
    def __init__(
        self,
        context: RequestContext,
        policy: ParcelPolicy,
        parcels: ParcelRepository,
        locations: Locations,
        return_legs: ReturnLegs,
        payments: PaymentStandings,
        journal: ParcelJournal,
        uninvolved: Uninvolved,
        *,
        visits: VisitRules,
    ) -> None:
        self._context = context
        self._policy = policy
        self._parcels = parcels
        self._locations = locations
        self._return_legs = return_legs
        self._payments = payments
        self._journal = journal
        self._uninvolved = uninvolved
        self._attempt_limit = visits.attempt_limit

    def permit(self, parcel_id: UUID) -> None:
        if not self._parcels.is_owned(self._policy.request_return(self._context.actor), parcel_id):
            raise refusals.parcel_not_found()

    def handle(self, command: RequestReturn) -> Parcel:
        scope = self._policy.request_return(self._context.actor)
        parcel = load_at_version(self._parcels, scope, command.parcel_id, command.version)
        by_staff = scope.organisation_id is None
        if by_staff:
            self._uninvolved.require(Subject("parcel", command.parcel_id), self._context.actor.id)
        if by_staff and command.staff_reason is None:
            raise refusals.staff_reason_needed()
        grounds = self._grounds(parcel.record, by_staff=by_staff)
        if grounds.already_planned:
            raise refusals.return_already_planned()
        reason = grounds.reason()
        if reason is None:
            raise refusals.return_not_possible()
        if by_staff and self._payments.waits_for_answer(command.parcel_id):
            raise refusals.answer_awaited()
        if not by_staff:
            _require_honest_seller(self._payments, parcel, will_pay_back=command.will_pay_back)
        try:
            leg = self._return_legs.plan(parcel.record)
        except ReturnNotPricedError:
            raise refusals.return_not_priced() from None
        with telling_the_person():
            parcel.plan_return(
                leg,
                reason,
                self._attempt_limit,
                self._context.now(),
                command.staff_reason if by_staff else None,
            )
        self._parcels.save(parcel)
        why = {"staff_reason": command.staff_reason} if by_staff else {}
        self._journal.record("parcel.return_requested", parcel, facts=why)
        return parcel

    def _grounds(self, record: ParcelRecord, *, by_staff: bool) -> ReturnGrounds:
        location_id = record.destination.location_id
        card = self._locations.cards([location_id]).get(location_id) if location_id else None
        return ReturnGrounds(
            status=record.status,
            already_planned=record.route.open_return_leg is not None,
            refused_at_door=record.door_refusal is not None,
            failed_attempts=record.failed_attempts,
            attempt_limit=self._attempt_limit,
            destination_unavailable=card is not None and not card.accepts_parcels,
            uncounted_visits=record.uncounted_visits,
            by_our_staff=by_staff,
        )


def _require_honest_seller(
    payments: PaymentStandings, parcel: Parcel, *, will_pay_back: bool
) -> None:
    """A seller who takes the goods back says first whether the recipient's money came, and if it
    did, that they will pay it back. Without this, silence would be worth money."""
    parcel_id = UUID(parcel.id)
    if payments.of([parcel_id]).get(parcel_id) == "CLAIMED_PAID":
        raise refusals.answer_payment_first()
    if payments.was_received(parcel_id) and not will_pay_back:
        raise refusals.pay_back_first(parcel.record.expected_on_delivery)
