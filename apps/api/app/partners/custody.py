"""Joins the custody applier to the parcel aggregate and to the places parcels take up."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import NoReturn, Protocol, get_args
from uuid import UUID, uuid4

from sqlalchemy.orm import Session

from app.features.custody.ports import ApplyFaultError, Evidence, MovementRefusedError
from app.features.parcels.domain.custody_failures import StoreConflict, after_failure
from app.features.parcels.domain.errors import ParcelError, RefusedError
from app.features.parcels.domain.facts import (
    AcceptedCustody,
    ApprovalReason,
    Arrival,
    ConfirmedPair,
    CustodyFacts,
    DoorReport,
    DualApproval,
    FailedVisit,
    PaymentFacts,
    Resumption,
)
from app.features.parcels.domain.money import Money
from app.features.parcels.domain.parcel import Parcel
from app.features.parcels.domain.quote import LegPlan
from app.features.parcels.domain.record import ParcelRecord
from app.features.parcels.domain.values import ConfirmedPhone
from app.features.parcels.ports import (
    ParcelRepository,
    ReturnLegs,
    ReturnNotPricedError,
    VisitRulesInForce,
)
from app.features.parcels.wiring import journal, parcels
from app.partners.returns import where_it_is
from app.shared.uow import UnitOfWork
from easylocker_rules import CustodyEvent, Decision, Holder, ParcelSize
from easylocker_rules import Parcel as RuleParcel
from easylocker_rules.custody import LegKind

PLACES = ("LOCATION", "COMPARTMENT")
NO_LONGER_EXPECTED = ("HANDOVER", "RETURN", "RETURN_HANDOVER", "TAKE_CUSTODY")


class Places(Protocol):
    """Each joins the caller's transaction, and none refuses for want of room."""

    def arrive(self, parcel_id: UUID, location_id: UUID, at: datetime) -> Arrival | None:
        """Turns the reservation into an occupied place, and says until when the parcel may
        wait, which is never less than the shortest notice from now. None when there is no such
        location."""

    def collected(
        self, parcel_id: UUID, going_to: UUID | None, size: ParcelSize, *, now_at: UUID | None
    ) -> None:
        """The seller let go of the parcel. The place at its destination is kept until it arrives,
        however long that takes, and now_at counts it when a shop took it in."""

    def pass_through(self, parcel_id: UUID, location_id: UUID, *, still_expected: bool) -> None:
        """The parcel is at a location on its way somewhere else, which counts it until it leaves.
        still_expected says whether the place reserved at its destination stays."""

    def keep_as_evidence(self, parcel_id: UUID, location_id: UUID) -> None:
        """The parcel is back where it was handed over, and stays until the dispute ends."""

    def leave(self, parcel_id: UUID) -> None:
        """Frees the place the parcel was in. A place reserved ahead of it stays."""

    def give_up(self, parcel_id: UUID) -> None:
        """Frees the place it was in or was to get. Harmless when there is none."""


class Payments(Protocol):
    def facts_for(self, record: ParcelRecord) -> PaymentFacts:
        """Read once per event: the rule and the aggregate must see the same answer."""


class PaymentClaims(Protocol):
    def paid(self, parcel_id: UUID, event_id: UUID, made_at: datetime) -> bool:
        """What the recipient told the holder. The parcel is locked. It never releases it."""


class CompartmentSites(Protocol):
    def location_of(self, compartment_id: str) -> str | None: ...

    def is_reserved_for(self, compartment_id: str, parcel_id: str) -> bool: ...


class Approvals(Protocol):
    def spend(
        self, parcel_id: UUID, operator_id: UUID, evidence: Evidence
    ) -> tuple[UUID, UUID] | None:
        """The two people who approved taking this parcel, each in their own session. None unless
        both did and may still decide that for the operator."""


class NumbersCorrected(Protocol):
    def had_left(self, parcel_id: UUID, left_at: datetime) -> str | None:
        """The number the parcel had when it left, if its seller changed it alone afterwards."""


@dataclass(frozen=True)
class ParcelFacts:
    payments: Callable[[Session], Payments]
    claims: Callable[[UnitOfWork], PaymentClaims]
    places: Callable[[UnitOfWork], Places]
    sites: Callable[[Session], CompartmentSites]
    approvals: Callable[[UnitOfWork], Approvals]
    visits: Callable[[Session, datetime], VisitRulesInForce]
    return_legs: Callable[[Session, datetime], ReturnLegs]
    numbers: Callable[[UnitOfWork], NumbersCorrected]


class ParcelsForCustody:
    def __init__(self, uow: UnitOfWork, facts: ParcelFacts) -> None:
        self._uow = uow
        self._facts = facts

    def lock(self, parcel_id: UUID) -> "ParcelInHand | None":
        saved = parcels(self._uow)
        parcel = saved.get_for_custody(parcel_id)
        if parcel is None:
            return None
        payments = self._facts.payments(self._uow.session).facts_for(parcel.record)
        return ParcelInHand(self._uow, self._facts, saved, parcel, payments)


class ParcelInHand:
    """The rule and the aggregate are given the same payment facts, read once."""

    def __init__(
        self,
        uow: UnitOfWork,
        facts: ParcelFacts,
        saved: ParcelRepository,
        parcel: Parcel,
        payments: PaymentFacts,
    ) -> None:
        self._uow = uow
        self._saved = saved
        self._facts = facts
        self._parcel = parcel
        self._payments = payments

    @property
    def holder(self) -> Holder:
        return self._parcel.holder

    @property
    def booked_at(self) -> datetime:
        return self._parcel.record.booked_at

    def for_rule(self) -> RuleParcel:
        return self._parcel.for_custody_rule(self._payments)

    def leg_kind(self, leg_id: str | None) -> LegKind | None:
        return self._parcel.leg_kind(leg_id)

    def apply(
        self,
        event: CustodyEvent,
        decision: Decision,
        *,
        device_id: UUID,
        effective_at: datetime,
        evidence: Evidence,
        cause_id: UUID,
    ) -> tuple[UUID, ...]:
        places = self._facts.places(self._uow)
        if self.collected_after_cancel(decision.movement):
            return self._collect_after_cancel(places, event, decision, effective_at, cause_id)
        waiting = {item.handover_id for item in self._parcel.record.unconfirmed}
        clock_went_back = "CLOCK_SUSPECT" in decision.flags
        arrived_at = self._uow.context.now() if clock_went_back else effective_at
        arrival = self._arrival(places, event, arrived_at)
        try:
            accepted = AcceptedCustody(event, decision, str(device_id), effective_at)
            facts = CustodyFacts(
                self._payments,
                arrival=arrival,
                door=self._door(evidence),
                approval=self._approval(event, evidence),
                decided_by_person=evidence.decided_by_person,
            )
            self._parcel.apply_custody(accepted, facts, self._uow.context.now())
        except ParcelError as error:
            _give_up(error)
        if arrival is None:
            self._settle_places(places, accepted)
        if decision.movement == "COLLECT":
            self._keep_number_of(effective_at)
        self._record("parcel.custody_changed", cause_id)
        still = {item.handover_id for item in self._parcel.record.unconfirmed}
        return tuple(UUID(handover_id) for handover_id in sorted(waiting - still))

    def _keep_number_of(self, left_at: datetime) -> None:
        """What the seller did alone after it had left was not theirs alone to do."""
        phone = self._facts.numbers(self._uow).had_left(UUID(self._parcel.id), left_at)
        if phone is not None:
            self._parcel.change_recipient_phone(ConfirmedPhone(phone), self._uow.context.now())

    def collected_after_cancel(self, movement: str | None) -> bool:
        return self._parcel.status == "CANCELLED" and movement == "COLLECT"

    def _collect_after_cancel(
        self,
        places: Places,
        event: CustodyEvent,
        decision: Decision,
        effective_at: datetime,
        cause_id: UUID,
    ) -> tuple[UUID, ...]:
        try:
            accepted = AcceptedCustody(event, decision, str(cause_id), effective_at)
            self._parcel.collect_after_cancel(accepted, str(uuid4()), self._uow.context.now())
        except ParcelError as error:
            _give_up(error)
        if event.to_holder.kind in PLACES:
            place = self._location_of(event.to_holder)
            places.pass_through(UUID(self._parcel.id), place, still_expected=False)
        self._record("parcel.collected_after_cancel", cause_id)
        return ()

    def go_on(self, case_id: UUID) -> None:
        now = self._uow.context.now()
        try:
            self._parcel.attach_case(str(case_id), now)
            again = self._leg_to_go_on()
            self._parcel.resolve_dispute_and_resume(str(case_id), Resumption(final_leg=again), now)
        except ParcelError as error:
            _give_up(error)
        self._record("parcel.dispute_resolved", case_id)

    def _leg_to_go_on(self) -> LegPlan | None:
        """A rider who took it back at the door goes there again, at no cost to the seller."""
        record = self._parcel.record
        if record.holder.kind != "RIDER" or record.route.open_legs:
            return None
        free = Money.zero(record.price.total.currency)
        return LegPlan(str(uuid4()), "FINAL", where_it_is(record), record.destination.place, free)

    def go_back(self, case_id: UUID) -> None:
        """Nothing is left to do when it is on its way back already."""
        if self._parcel.status != "DISPUTED":
            return
        now = self._uow.context.now()
        try:
            leg = self._facts.return_legs(self._uow.session, now).plan(self._parcel.record)
            self._parcel.attach_case(str(case_id), now)
            self._parcel.resolve_dispute_with_return(str(case_id), leg, now)
        except ReturnNotPricedError:
            raise MovementRefusedError("ReturnNotPriced") from None
        except ParcelError as error:
            _give_up(error)
        self._record("parcel.dispute_resolved", case_id)

    def confirm(self, event: CustodyEvent, decision: Decision, *, cause_id: UUID) -> None:
        before = self._parcel.version
        try:
            self._parcel.confirm_handover(ConfirmedPair(event, decision), self._uow.context.now())
        except ParcelError as error:
            raise ApplyFaultError(type(error).__name__) from error
        if self._parcel.version != before:
            self._record("parcel.handover_confirmed", cause_id)

    def payment_claimed(self, event_id: UUID, made_at: datetime) -> None:
        self._facts.claims(self._uow).paid(UUID(self._parcel.id), event_id, made_at)

    def refused(self, reason: str, event_id: UUID) -> bool:
        try:
            self._parcel.refuse(reason, self._uow.context.now())  # type: ignore[arg-type]
        except RefusedError:
            return False
        self._record("parcel.refused", event_id)
        return True

    def visit_failed(self, reason: str, at: datetime, event_id: UUID) -> bool:
        now, said_paid = self._uow.context.now(), self._payments.claimed_before
        rules = self._facts.visits(self._uow.session, now).visits()
        try:
            visit = FailedVisit(reason, at, said_paid)  # type: ignore[arg-type]
            self._parcel.record_failed_attempt(visit, rules, now)
        except RefusedError:
            return False
        self._record("parcel.visit_failed", event_id)
        return True

    def _record(self, action: str, cause_id: UUID) -> None:
        self._saved.save(self._parcel)
        journal(self._uow).record(action, self._parcel, cause_id=cause_id)

    def _arrival(self, places: Places, event: CustodyEvent, at: datetime) -> Arrival | None:
        if not self._parcel.needs_arrival(event):
            return None
        arrival = places.arrive(UUID(self._parcel.id), self._location_of(event.to_holder), at)
        if arrival is None:
            raise MovementRefusedError("UnknownLocation")
        return arrival

    def _settle_places(self, places: Places, accepted: AcceptedCustody) -> None:
        """Every place that holds the parcel counts it, also on its way through. The one it has at
        its destination stays reserved meanwhile."""
        parcel_id, event = UUID(self._parcel.id), accepted.event
        if accepted.movement == "COLLECT":
            self._settle_collection(places, event.to_holder)
            return
        still_expected = accepted.movement not in NO_LONGER_EXPECTED
        if accepted.movement == "PUT_BACK" and event.to_holder.kind in PLACES:
            places.keep_as_evidence(parcel_id, self._location_of(event.to_holder))
        elif event.to_holder.kind in PLACES:
            place = self._location_of(event.to_holder)
            places.pass_through(parcel_id, place, still_expected=still_expected)
        elif not still_expected:
            places.give_up(parcel_id)
        elif event.from_holder.kind in PLACES:
            places.leave(parcel_id)

    def _settle_collection(self, places: Places, taker: Holder) -> None:
        record = self._parcel.record
        going_to = record.destination.location_id
        places.collected(
            UUID(record.id),
            UUID(going_to) if going_to else None,
            record.size,
            now_at=self._location_of(taker) if taker.kind in PLACES else None,
        )

    def _location_of(self, holder: Holder) -> UUID:
        location_id: str | None = holder.id
        if holder.kind == "COMPARTMENT":
            location_id = self._facts.sites(self._uow.session).location_of(holder.id)
        if location_id is None:
            raise MovementRefusedError("UnknownCompartment")
        return UUID(location_id)

    def _door(self, evidence: Evidence) -> DoorReport | None:
        door = evidence.door
        if door is None:
            return None
        sites = self._facts.sites(self._uow.session)
        return DoorReport(
            location_id=str(self._location_of(Holder("COMPARTMENT", door.compartment_id))),
            compartment_id=door.compartment_id,
            reserved_for_parcel=sites.is_reserved_for(door.compartment_id, self._parcel.id),
            opened=door.opened,
            closed=door.closed,
            item_inside=door.item_inside,
        )

    def _approval(self, event: CustodyEvent, evidence: Evidence) -> DualApproval | None:
        if event.kind != "TAKE_CUSTODY":
            return None
        people = self._facts.approvals(self._uow).spend(
            UUID(self._parcel.id), UUID(event.to_holder.id), evidence
        )
        if people is None:
            raise MovementRefusedError("NotApprovedByTwo")
        first, second = (str(person) for person in people)
        known = evidence.reason in get_args(ApprovalReason)
        return DualApproval(
            first,
            second,
            evidence.reason if known else "OTHER",  # type: ignore[arg-type]
            "" if known else evidence.reason,
        )


def _give_up(error: ParcelError) -> NoReturn:
    after = after_failure(error)
    if isinstance(after, StoreConflict):
        raise MovementRefusedError(after.refusal) from error
    raise ApplyFaultError(type(error).__name__) from error
