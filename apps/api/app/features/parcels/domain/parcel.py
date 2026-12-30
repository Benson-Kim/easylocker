from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta, timezone
from functools import partial
from types import MappingProxyType
from typing import Literal

from app.features.parcels.domain import events
from app.features.parcels.domain.errors import (
    AlreadyRefusedError,
    CaseMismatchError,
    ContentsNotSeenError,
    DeadlineNotReachedError,
    DeadlinePausedError,
    DecisionMismatchError,
    DisposalNotAllowedError,
    ExtensionRefusedError,
    FinalLegStartedError,
    GuardRefusedError,
    HandoverInProgressError,
    IllegalParcelTransitionError,
    InvalidParcelDataError,
    MissingFactError,
    NoCapacityError,
    NoOpenLegError,
    ParcelOnHoldError,
    PaymentOutstandingError,
    RecipientRefusedError,
    ReturnNotAllowedError,
    StaleDecisionError,
    TimeOwedError,
)
from app.features.parcels.domain.events import EventMaker
from app.features.parcels.domain.facts import (
    MOVES,
    AcceptedCustody,
    ApprovedClaim,
    Arrival,
    CancelReason,
    ConfirmedPair,
    CustodyFacts,
    DisposalRule,
    DualApproval,
    ExpiryCheck,
    ExtensionTerms,
    FailedVisit,
    FeeSettlement,
    HoldStanding,
    PaymentFacts,
    RecipientConsent,
    RedirectOffer,
    RefusalFinding,
    RefusalReason,
    ReportedProblem,
    Resumption,
    ReturnReason,
    StaffReason,
    VisitRules,
)
from app.features.parcels.domain.leg_history import leg_events, moved_leg_id
from app.features.parcels.domain.legs import Carrier, LegFailure, Route
from app.features.parcels.domain.money import Money
from app.features.parcels.domain.movements import (
    apply_movement,
    arrived_at_point,
    is_arrival,
    point_event,
)
from app.features.parcels.domain.quote import ChosenOption, LegPlan, Licensee, require_fit
from app.features.parcels.domain.record import (
    Acceptance,
    BookedVia,
    Cancellation,
    Dispute,
    DoorRefusal,
    ParcelRecord,
    UnconfirmedHandoff,
)
from app.features.parcels.domain.transitions import (
    ALLOWED_STATES,
    ALSO_ON_HOLD,
    GIVES_IT_OUT,
    CommandName,
    require_allowed,
)
from app.features.parcels.domain.values import (
    ConfirmedPhone,
    DeclaredContents,
    Destination,
    Place,
    RecipientSnapshot,
    TrackingNumber,
    require_aware,
    require_member,
    require_text,
)
from easylocker_rules import CustodyEvent, Delivery, Holder, ParcelSize
from easylocker_rules import Parcel as CustodyParcel
from easylocker_rules.custody import LegKind, MovementKind, ParcelState

_EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)

EndedState = Literal["CANCELLED", "DISPOSED", "LOST", "DAMAGED", "SEIZED"]

_ON_THE_WAY: frozenset[ParcelState] = frozenset({"IN_TRANSIT", "AT_HUB"})

RETURN_REASONS: Mapping[ReturnReason, frozenset[ParcelState]] = MappingProxyType(
    {
        "ATTEMPTS_EXHAUSTED": _ON_THE_WAY,
        "DESTINATION_UNAVAILABLE": _ON_THE_WAY,
        "REFUSED_BY_RECIPIENT": _ON_THE_WAY | {"EXPIRED"},
        "UNCLAIMED": frozenset({"EXPIRED"}),
        "REPLANNED": frozenset({"RETURNING"}),
        "RECLAIMED_BY_SELLER": frozenset({"IN_CUSTODY"}),
        "NOT_DELIVERABLE": _ON_THE_WAY,
    }
)


@dataclass(frozen=True)
class Booking:
    parcel_id: str
    tracking_number: TrackingNumber
    seller_organisation_id: str
    booked_via: BookedVia
    recipient: RecipientSnapshot
    size: ParcelSize
    contents: DeclaredContents
    option: ChosenOption
    expected_on_delivery: Money
    acceptance: Acceptance = field(default_factory=Acceptance)

    def __post_init__(self) -> None:
        require_text(self.parcel_id, "a parcel id")
        require_member(self.booked_via, BookedVia, "a booking channel")
        if self.option.legs[0].from_place != Place("SELLER", self.seller_organisation_id):
            raise InvalidParcelDataError("the route starts at another seller")
        currency = self.option.total.currency
        _require_currency(self.expected_on_delivery, currency)
        if self.contents.declared_value is not None:
            _require_currency(self.contents.declared_value, currency)
        _require_payable_at(self.option.destination, self.expected_on_delivery)
        if self.acceptance.contents_check_required and not self._passes_a_staffed_point:
            raise InvalidParcelDataError("nobody could see the contents on this route")

    @property
    def _passes_a_staffed_point(self) -> bool:
        to_a_point = self.option.destination.kind == "POINT"
        return to_a_point or self.acceptance.drop_off_location_id is not None


class Parcel:
    """State lives in one frozen record, so a refused command leaves nothing half changed.

    hold says whether people stopped it. Whoever loads the parcel looks that up, so no command can
    forget to ask."""

    def __init__(self, record: ParcelRecord, hold: HoldStanding = MOVES) -> None:
        record.verify()
        self._record = record
        self._hold = hold
        self._events: list[events.ParcelEvent] = []

    @classmethod
    def book(cls, booking: Booking, now: datetime) -> "Parcel":
        """Without a platform fee there is no payment to wait for, so it is ready at once."""
        require_aware(now)
        option = booking.option
        option.require_usable(booking.size, now)
        owes_nothing = option.platform_fee.is_zero
        parcel = cls(
            ParcelRecord(
                id=booking.parcel_id,
                version=1,
                tracking_number=booking.tracking_number,
                seller_organisation_id=booking.seller_organisation_id,
                booked_via=booking.booked_via,
                booked_at=now,
                recipient=booking.recipient,
                size=booking.size,
                contents=booking.contents,
                service=option.service,
                price=option.price,
                destination=option.destination,
                expected_on_delivery=booking.expected_on_delivery,
                status="READY" if owes_nothing else "BOOKED",
                holder=Holder("SELLER", booking.seller_organisation_id),
                route=Route.planned(option.legs),
                acceptance=booking.acceptance,
            )
        )
        parcel._events.append(
            events.ParcelBooked(
                header=events.EventHeader(booking.parcel_id, 1, None, "BOOKED", now, now),
                tracking_number=booking.tracking_number.value,
                seller_organisation_id=booking.seller_organisation_id,
                service=option.service,
                destination_kind=option.destination.kind,
            )
        )
        if owes_nothing:
            header = events.EventHeader(booking.parcel_id, 1, "BOOKED", "READY", now, now)
            parcel._events.append(events.ParcelReady(header=header))
        return parcel

    @property
    def record(self) -> ParcelRecord:
        return self._record

    @property
    def id(self) -> str:
        return self._record.id

    @property
    def version(self) -> int:
        return self._record.version

    @property
    def status(self) -> ParcelState:
        return self._record.status

    @property
    def holder(self) -> Holder:
        return self._record.holder

    @property
    def is_on_hold(self) -> bool:
        return self._hold.on_hold

    @property
    def awaits_handover(self) -> bool:
        """The seller still has it."""
        return self._record.status in ("BOOKED", "READY")

    @property
    def needs_its_place(self) -> bool:
        """It is still to arrive at the point or locker it was sent to."""
        record = self._record
        coming = self.awaits_handover or record.status in _ON_THE_WAY
        return (
            coming
            and record.destination.location_id is not None
            and record.route.open_return_leg is None
        )

    @property
    def liable_holder(self) -> Holder:
        """The earliest releasing side still waiting for a confirmation, or the holder."""
        waiting = self._record.unconfirmed
        return waiting[0].from_holder if waiting else self._record.holder

    def pull_events(self) -> tuple[events.ParcelEvent, ...]:
        pulled = tuple(self._events)
        self._events.clear()
        return pulled

    def for_custody_rule(self, payments: PaymentFacts) -> CustodyParcel:
        delivery = self._record.delivery
        return CustodyParcel(
            state=self._record.status,
            holder=self._record.holder,
            payment_outstanding=not payments.platform_fee_settled,
            delivery=None
            if delivery is None
            else Delivery(
                device_id=delivery.device_id,
                from_holder=delivery.from_holder,
                effective_at_ms=(delivery.delivered_at - _EPOCH) // timedelta(milliseconds=1),
            ),
        )

    def leg_kind(self, leg_id: str | None) -> LegKind | None:
        """What the custody rule wants to know about an event's leg. None when it is unknown."""
        return next((leg.kind for leg in self._record.route.legs if leg.id == leg_id), None)

    def needs_arrival(self, event: CustodyEvent) -> bool:
        movement = self._movement_of(event)
        return movement is not None and is_arrival(self._record, movement, event.to_holder)

    def _movement_of(self, event: CustodyEvent) -> MovementKind | None:
        return event.movement(self.leg_kind(event.leg_id))

    def confirm_fee(self, settlement: FeeSettlement, now: datetime) -> None:
        self._require("confirm_fee", now)
        if not settlement.amount.covers(self._record.price.platform_fee):
            raise PaymentOutstandingError("platform fee")
        self._commit(now, replace(self._record, status="READY"), partial(events.ParcelReady))

    def cancel(self, reason: CancelReason, now: datetime, note: str = "") -> None:
        self._require("cancel", now)
        require_member(reason, CancelReason, "a cancel reason")
        self._commit(
            now,
            replace(self._closed("CANCELLED"), cancellation=Cancellation(reason, note)),
            partial(events.ParcelCancelled, reason=reason),
        )

    def recipient_refuse(self, now: datetime) -> None:
        self._require("recipient_refuse", now)
        self._commit(now, self._closed("CANCELLED"), partial(events.ParcelRefusedBeforeDispatch))

    def _closed(self, status: EndedState) -> ParcelRecord:
        return replace(self._record, status=status, route=self._record.route.abandoned(status))

    def correct_recipient_phone(self, phone: ConfirmedPhone, now: datetime) -> None:
        self._require("correct_recipient_phone", now)
        if self._record.route.final_leg_has_started:
            raise FinalLegStartedError("the final leg has started")
        recipient = replace(self._record.recipient, phone=phone)
        self._commit(
            now,
            replace(self._record, recipient=recipient),
            partial(events.RecipientPhoneCorrected),
        )

    def assign_leg(
        self, leg_id: str, carrier: Carrier, now: datetime, licensee: Licensee | None = None
    ) -> None:
        self._require("assign_leg", now)
        _require_carrier(carrier)
        self._commit(
            now,
            replace(self._record, route=self._record.route.assign(leg_id, carrier, licensee)),
            _assigned(leg_id, carrier),
        )

    def reassign_leg(
        self,
        leg_id: str,
        carrier: Carrier,
        replacement_leg_id: str,
        changed_by: str,
        now: datetime,
        licensee: Licensee | None = None,
    ) -> None:
        """Gives an assigned leg to someone else before it starts, and keeps who decided it."""
        self._require("reassign_leg", now)
        _require_carrier(carrier)
        require_text(changed_by, "who changed the leg")
        route = self._record.route.reassign(
            leg_id, carrier, replacement_leg_id, changed_by, licensee
        )
        self._commit(
            now,
            replace(self._record, route=route),
            partial(
                events.LegReplaced,
                leg_id=leg_id,
                replacement_leg_id=replacement_leg_id,
                changed_by=changed_by,
            ),
            _assigned(replacement_leg_id, carrier),
        )

    def fail_leg(
        self,
        leg_id: str,
        reason: LegFailure,
        replacement_leg_id: str,
        now: datetime,
        note: str = "",
    ) -> None:
        """A failed leg is always replanned, so the parcel keeps a route to its destination."""
        self._require("fail_leg", now)
        route = self._record.route.replace_failed(leg_id, reason, replacement_leg_id, note)
        self._commit(
            now,
            replace(self._record, route=route),
            partial(
                events.LegReplaced,
                leg_id=leg_id,
                replacement_leg_id=replacement_leg_id,
                changed_by=None,
            ),
        )

    def start_final_leg(self, now: datetime) -> None:
        self._require("start_final_leg", now)
        if self._record.destination.kind != "DOOR":
            raise GuardRefusedError("only a door delivery goes out for delivery")
        if self._record.holder.kind != "RIDER":
            raise GuardRefusedError("no rider holds the parcel")
        if self._record.door_refusal is not None:
            raise RecipientRefusedError("the recipient refused and has not agreed since")
        route = self._record.route.start_final_leg(self._record.holder.id, now)
        leg_id = route.open_legs[0].id
        self._commit(
            now,
            replace(self._record, status="OUT_FOR_DELIVERY", route=route),
            partial(events.ParcelOutForDelivery, leg_id=leg_id),
        )

    def record_failed_attempt(self, visit: FailedVisit, rules: VisitRules, now: datetime) -> None:
        """A rider was at the door, or tried to be, and has the parcel still."""
        self._require("record_failed_attempt", now)
        record = self._record
        if record.destination.kind != "DOOR" or record.holder.kind != "RIDER":
            raise GuardRefusedError("no rider is taking the parcel to a door")
        if record.route.open_return_leg is not None:
            raise GuardRefusedError("the parcel is already going back to the seller")
        self._count_visit(visit, rules, now, replace(record, status="IN_TRANSIT"))

    def record_late_visit(self, visit: FailedVisit, rules: VisitRules, now: datetime) -> None:
        """A rider who has handed the parcel on by now was at the door before that, and their phone
        only says so today. It counts, and moves nothing."""
        self._require("record_late_visit", now)
        record = self._record
        if record.destination.kind != "DOOR":
            raise GuardRefusedError("no rider was taking the parcel to a door")
        if record.route.open_return_leg is not None:
            raise GuardRefusedError("the parcel is already going back to the seller")
        self._count_visit(visit, rules, now, record)

    def give_a_try_back(self, now: datetime) -> None:
        """A person found out that nobody was at the door."""
        self._require("give_a_try_back", now)
        record = self._record
        if record.failed_attempts == 0:
            raise GuardRefusedError("no try was used up")
        attempts = record.failed_attempts - 1
        self._commit(
            now,
            replace(record, failed_attempts=attempts),
            partial(events.TryGivenBack, attempts=attempts),
        )

    def _count_visit(
        self, visit: FailedVisit, rules: VisitRules, now: datetime, after: ParcelRecord
    ) -> None:
        last = self._record.last_visit_at
        near_the_last = last is not None and abs(visit.at - last) < rules.between
        same_visit = near_the_last or visit.with_another
        uses_up = visit.uses_up_a_try(left_early_counts=rules.left_early_counts)
        counts, excused = uses_up and not same_visit, not uses_up and not same_visit
        attempts = self._record.failed_attempts + counts
        latest = visit.at if last is None else max(last, visit.at)
        self._commit(
            now,
            replace(
                after,
                failed_attempts=attempts,
                uncounted_visits=self._record.uncounted_visits + excused,
                last_visit_at=last if same_visit else latest,
            ),
            partial(
                events.DeliveryAttemptFailed,
                reason=visit.reason,
                attempts=attempts,
                uses_up_a_try=counts,
            ),
        )

    def refuse(
        self,
        reason: RefusalReason,
        now: datetime,
        *,
        in_doubt: bool = False,
        by_an_earlier_rider: bool = False,
        by_recipient: bool = False,
    ) -> None:
        """The recipient saw it and does not want it. Whoever has it keeps it until it goes back.
        Nobody waits any longer, and it is no failed visit. While it is still there the recipient
        can change their mind: their code goes on working. The phone of a rider can say so after
        the next one said that it took the parcel, which moves nothing. Saying it again is
        refused, so nobody talks a doubt away, except the recipient themselves."""
        self._require("refuse", now)
        require_member(reason, RefusalReason, "a reason to refuse")
        record = self._record
        if record.route.open_return_leg is not None:
            raise GuardRefusedError("the parcel is already going back to the seller")
        waited = record.status in ALLOWED_STATES["expire"]
        if record.status == "EXPIRED" and not by_recipient:
            raise GuardRefusedError("its time is over, so only the recipient can still say it")
        waited = waited or record.status == "EXPIRED"
        at_a_door = record.destination.kind == "DOOR" and (
            record.status in _ON_THE_WAY if by_an_earlier_rider else record.holder.kind == "RIDER"
        )
        if not at_a_door and (not waited or by_an_earlier_rider):
            raise GuardRefusedError("nobody was offering the parcel to its recipient")
        before = record.door_refusal
        is_news = before is None or before.reason is None
        if not is_news and (not by_recipient or (before is not None and before.by_recipient)):
            raise AlreadyRefusedError("the recipient refused it before")
        offered: ParcelState = "EXPIRED" if waited else "IN_TRANSIT"
        self._commit(
            now,
            replace(
                record,
                status=record.status if by_an_earlier_rider else offered,
                deadline_paused_since=None,
                door_refusal=DoorRefusal(now, reason, in_doubt, by_recipient),
            ),
            partial(events.RecipientRefusedParcel, reason=reason),
        )

    def doubt_refusal(self, why: Literal["DENIED", "NOT_TOLD"], now: datetime) -> None:
        """The recipient says that they never refused it, or was never told. It goes nowhere until
        a person knows."""
        self._answer_refusal(why, now)

    def uphold_refusal(self, now: datetime) -> None:
        """A person found out that it is true, so it goes back."""
        self._answer_refusal("TRUE", now)

    def _answer_refusal(self, finding: RefusalFinding, now: datetime) -> None:
        self._require("answer_refusal", now)
        refusal = self._record.door_refusal
        if refusal is None:
            raise GuardRefusedError("the recipient has not refused the parcel")
        if self._record.route.open_return_leg is not None:
            raise GuardRefusedError("the parcel is already going back to the seller")
        self._commit(
            now,
            replace(self._record, door_refusal=replace(refusal, in_doubt=finding != "TRUE")),
            partial(events.RefusalAnswered, in_doubt=finding != "TRUE", reason=finding),
        )

    def accept_redelivery(self, consent: RecipientConsent, now: datetime) -> None:
        """At a place the recipient gets what is left of their time to collect it."""
        self._require("accept_redelivery", now)
        record = self._record
        if record.door_refusal is None:
            raise GuardRefusedError("the recipient has not refused the parcel")
        if record.route.open_return_leg is not None:
            raise GuardRefusedError("the parcel is already going back to the seller")
        self._require_newer_than_refusal(consent)
        has_time = record.pickup_deadline is not None and record.pickup_deadline > now
        status = record.status
        if status == "EXPIRED" and has_time:
            status = "IN_LOCKER" if record.holder.kind == "COMPARTMENT" else "AT_POINT"
        self._commit(
            now,
            replace(record, status=status, door_refusal=None),
            partial(events.RedeliveryAccepted, consent_record_id=consent.record_id),
        )

    def _require_newer_than_refusal(self, consent: RecipientConsent) -> None:
        refusal = self._record.door_refusal
        if refusal is not None and consent.given_at < refusal.refused_at:
            raise RecipientRefusedError("the consent is older than the refusal")

    def redirect(
        self,
        offer: RedirectOffer,
        consent: RecipientConsent,
        now: datetime,
        arrival: Arrival | None = None,
    ) -> None:
        """`arrival` is needed only when the parcel already lies at the new destination. That is
        also possible at a hub, where any other redirect waits until it is on its way again."""
        record = self._record
        already_there = self._held_at == offer.destination.place
        require_aware(now)
        self._require_no_hold("redirect")
        if record.status != "AT_HUB" or not already_there:
            self._require("redirect", now)
        if record.route.open_return_leg is not None:
            raise GuardRefusedError("the parcel is already going back to the seller")
        self._require_newer_than_refusal(consent)
        if not offer.has_capacity:
            raise NoCapacityError("the new destination has no capacity")
        require_fit(record.size, offer.size_limit)
        _require_payable_at(offer.destination, record.expected_on_delivery)
        self._require_own_currency(offer.final_leg)
        if not record.acceptance.may_be_redirected_to(offer.destination):
            raise ContentsNotSeenError("a first parcel goes to a staffed point")
        if not already_there:
            record.route.require_final_leg_from(offer.final_leg, self._held_at)
        after = replace(
            record,
            destination=offer.destination,
            route=record.route.with_final_leg(offer.final_leg),
            redirect_consent_at=consent.given_at,
            door_refusal=None,
        )
        makers: tuple[EventMaker, ...] = (
            partial(
                events.ParcelRedirected,
                destination_kind=offer.destination.kind,
                consent_record_id=consent.record_id,
            ),
        )
        if already_there and offer.destination.kind == "POINT":
            route = after.route.reached(offer.destination.place, offer.final_leg.id, now)
            arrived = arrived_at_point(replace(after, route=route), record.holder.id, arrival)
            after, makers = arrived.after, makers + arrived.makers
        self._commit(now, after, *makers)

    @property
    def _held_at(self) -> Place | None:
        holder = self._record.holder
        return Place("LOCATION", holder.id) if holder.kind == "LOCATION" else None

    def _require_own_currency(self, plan: LegPlan) -> None:
        _require_currency(plan.price, self._record.price.total.currency)

    def open_dispute(self, case_id: str, reason: ReportedProblem, now: datetime) -> None:
        self._require("open_dispute", now)
        require_text(case_id, "a case id")
        require_member(reason, ReportedProblem, "a dispute reason")
        dispute = Dispute(reason, case_id, now, resume_status=self._record.status)
        self._commit(
            now,
            replace(self._record, status="DISPUTED", dispute=dispute),
            partial(events.ParcelDisputed, reason=reason, case_id=case_id),
        )

    def attach_case(self, case_id: str, now: datetime) -> None:
        """A dispute that began with a put-back has no case until support opens one."""
        self._require("attach_case", now)
        require_text(case_id, "a case id")
        dispute = self._dispute()
        if dispute.case_id is not None:
            raise CaseMismatchError("the dispute already has a case")
        self._commit(
            now,
            replace(self._record, dispute=replace(dispute, case_id=case_id)),
            partial(events.DisputeCaseAttached, case_id=case_id),
        )

    def resolve_dispute_and_resume(
        self, case_id: str, resumption: Resumption, now: datetime
    ) -> None:
        """The pickup deadline moves by the time the parcel waited there in dispute."""
        dispute = self._disputed_in(case_id, now)
        deadline, paused_since = self._record.pickup_deadline, self._record.deadline_paused_since
        if deadline is not None:
            stopped_at = min(dispute.deadline_stopped_at, paused_since or now)
            held = now - stopped_at - resumption.paused_while_held
            deadline += max(held, timedelta(0))
        after = replace(
            self._record,
            status=dispute.resume_status,
            dispute=None,
            pickup_deadline=deadline,
            deadline_paused_since=now if paused_since else None,
            route=self._route_to_resume(dispute.resume_status, resumption.final_leg, now),
        )
        makers: tuple[EventMaker, ...] = (partial(events.DisputeResolved, case_id=case_id),)
        if dispute.arrival is not None and deadline is not None:
            makers += (point_event(after.holder.id, deadline, dispute.arrival.over_capacity),)
        self._commit(now, after, *makers)

    def _route_to_resume(
        self, status: ParcelState, final_leg: LegPlan | None, now: datetime
    ) -> Route:
        route = self._record.route
        needs_leg = status in _ON_THE_WAY and not route.open_legs
        if final_leg is None:
            if needs_leg:
                raise NoOpenLegError("the parcel needs a new final leg, or a return")
            return route
        if not needs_leg:
            raise InvalidParcelDataError("the parcel does not need a new final leg")
        if final_leg.to_place != self._record.destination.place:
            raise InvalidParcelDataError("the new final leg does not end at the destination")
        self._require_own_currency(final_leg)
        route.require_final_leg_from(final_leg, self._held_at)
        renewed, holder = route.with_final_leg(final_leg), self._record.holder
        if holder.kind == "RIDER" and not route.open_legs:
            return renewed.picked_up(holder.id, final_leg.id, now)
        return renewed

    def resolve_dispute_with_return(self, case_id: str, return_leg: LegPlan, now: datetime) -> None:
        self._disputed_in(case_id, now)
        self._commit(
            now,
            replace(
                self._record,
                status="RETURNING",
                dispute=None,
                route=self._sent_back(return_leg),
            ),
            partial(events.DisputeResolved, case_id=case_id),
            partial(events.ReturnPlanned, leg_id=return_leg.id, reason="DISPUTE_DECIDED"),
            partial(events.ParcelReturning),
        )

    def _disputed_in(self, case_id: str, now: datetime) -> Dispute:
        self._require("resolve_dispute", now)
        require_text(case_id, "a case id")
        dispute = self._dispute()
        if dispute.case_id is None:
            raise CaseMismatchError("no case is attached to the dispute yet")
        if dispute.case_id != case_id:
            raise CaseMismatchError("the dispute belongs to another case")
        return dispute

    def _dispute(self) -> Dispute:
        if self._record.dispute is None:
            raise MissingFactError("dispute")
        return self._record.dispute

    def expire(self, check: ExpiryCheck, now: datetime) -> None:
        self._require("expire", now)
        if self._hold.owes_time:
            raise TimeOwedError("its recipient was not given the time of the hold back yet")
        if self.deadline_is_paused or check.answer_awaited:
            raise DeadlinePausedError("the recipient waits for an answer")
        paused = max(check.paused_for, self._record.deadline_paused)
        if now < self._pickup_deadline() + paused:
            raise DeadlineNotReachedError("the pickup deadline has not passed")
        if check.handover_in_progress(now):
            raise HandoverInProgressError("a handover has started")
        self._commit(
            now,
            replace(self._record, status="EXPIRED", deadline_paused=paused),
            partial(events.ParcelExpired),
        )

    def extend_deadline(self, by: timedelta, terms: ExtensionTerms, now: datetime) -> None:
        self._require("extend_deadline", now)
        if by <= timedelta(0):
            raise InvalidParcelDataError("an extension must be longer than zero")
        if by > terms.max_length:
            raise ExtensionRefusedError("the extension is longer than allowed")
        if not terms.has_space:
            raise ExtensionRefusedError("the location has no space")
        if self._record.deadline_extensions >= terms.max_extensions:
            raise ExtensionRefusedError("the extension limit is reached")
        deadline = self._pickup_deadline() + by
        paused = max(terms.paused_for, self._record.deadline_paused)
        if deadline + paused <= (self._record.deadline_paused_since or now):
            raise ExtensionRefusedError("the extended deadline would already have passed")
        self._commit(
            now,
            replace(
                self._record,
                pickup_deadline=deadline,
                deadline_paused=paused,
                deadline_extensions=self._record.deadline_extensions + 1,
            ),
            partial(events.DeadlineExtended, pickup_deadline=deadline),
        )

    def pause_deadline(self, now: datetime) -> None:
        """From now on waiting costs the recipient nothing."""
        self._require("pause_deadline", now)
        self._pickup_deadline()
        if self.deadline_is_paused:
            raise DeadlinePausedError("the deadline is paused already")
        after = replace(self._record, deadline_paused_since=now)
        self._commit(now, after, partial(events.DeadlinePaused))

    def resume_deadline(self, now: datetime) -> None:
        """The deadline moves by the time it was paused. A dispute stops the deadline too, and
        gives back its own time when it is resolved."""
        require_aware(now)
        since, dispute = self._record.deadline_paused_since, self._record.dispute
        if since is None:
            raise GuardRefusedError("the deadline is not paused")
        until = min(now, dispute.deadline_stopped_at) if dispute else now
        deadline = self._pickup_deadline() + max(until - since, timedelta(0))
        self._commit(
            now,
            replace(self._record, pickup_deadline=deadline, deadline_paused_since=None),
            partial(events.DeadlineResumed, pickup_deadline=deadline),
        )

    def give_back_time(self, since: datetime, until: datetime, now: datetime) -> bool:
        """The place could not be relied on between these two moments. False when that cost the
        recipient nothing, because their time stood still anyway."""
        self._require_waiting(now)
        until = min(until, self._record.deadline_paused_since or until)
        if until <= since:
            return False
        deadline = self._pickup_deadline() + (until - since)
        after = replace(self._record, pickup_deadline=deadline)
        self._commit(now, after, partial(events.DeadlineExtended, pickup_deadline=deadline))
        return True

    def leave_time_to_collect(self, until: datetime, now: datetime) -> None:
        """The recipient has just heard that they can come. It never shortens their time, and does
        not count as one of their extensions."""
        self._require_waiting(now)
        if self._pickup_deadline() + self._record.deadline_paused >= until:
            raise GuardRefusedError("the recipient has that much time already")
        after = replace(self._record, pickup_deadline=until, deadline_paused=timedelta(0))
        self._commit(now, after, partial(events.DeadlineExtended, pickup_deadline=until))

    @property
    def deadline_is_paused(self) -> bool:
        return self._record.deadline_paused_since is not None

    @property
    def may_pause_deadline(self) -> bool:
        return self._record.has_a_deadline and not self.deadline_is_paused

    def _pickup_deadline(self) -> datetime:
        if self._record.pickup_deadline is None:
            raise MissingFactError("pickup deadline")
        return self._record.pickup_deadline

    def plan_return(
        self,
        return_leg: LegPlan,
        reason: ReturnReason,
        attempt_limit: int,
        now: datetime,
        staff_reason: StaffReason | None = None,
    ) -> None:
        """Plans the way back. The state changes when a RETURN is applied on that leg."""
        self._require("plan_return", now)
        require_member(reason, ReturnReason, "a return reason")
        if attempt_limit < 1:
            raise InvalidParcelDataError("an attempt limit starts at 1")
        if self._record.status not in RETURN_REASONS[reason]:
            raise ReturnNotAllowedError(f"{reason} is no reason while {self._record.status}")
        refusal = self._record.door_refusal
        if reason != "RECLAIMED_BY_SELLER" and refusal is not None and refusal.in_doubt:
            raise ReturnNotAllowedError("nobody knows yet whether the recipient refused it")
        if reason == "ATTEMPTS_EXHAUSTED" and self._record.failed_attempts < attempt_limit:
            raise ReturnNotAllowedError("delivery attempts remain")
        if reason == "NOT_DELIVERABLE" and self._record.uncounted_visits < attempt_limit:
            raise ReturnNotAllowedError("the door was not tried often enough")
        if reason == "DESTINATION_UNAVAILABLE" and self._record.destination.kind == "DOOR":
            raise ReturnNotAllowedError("only a point or a locker can be unavailable")
        self._commit(
            now,
            replace(self._record, route=self._sent_back(return_leg)),
            partial(
                events.ReturnPlanned,
                leg_id=return_leg.id,
                reason=reason,
                staff_reason=staff_reason,
            ),
        )

    def _sent_back(self, return_leg: LegPlan) -> Route:
        if return_leg.to_place != Place("SELLER", self._record.seller_organisation_id):
            raise InvalidParcelDataError("a return ends at the parcel's own seller")
        self._require_own_currency(return_leg)
        return self._record.route.sent_back(return_leg)

    def dispose(self, rule: DisposalRule | None, approval: DualApproval, now: datetime) -> None:
        self._require("dispose", now)
        if rule is None:
            raise DisposalNotAllowedError("no disposal rule is configured for the country")
        since = self._record.in_custody_since
        if since is None or now < since + rule.storage_period:
            raise DisposalNotAllowedError("the storage period has not elapsed")
        self._commit(
            now,
            replace(self._closed("DISPOSED"), disposal_approval=approval),
            partial(
                events.ParcelDisposed,
                country=rule.country,
                first_approver_id=approval.first_approver_id,
                second_approver_id=approval.second_approver_id,
                reason=approval.reason,
            ),
        )

    def seize(self, hold_id: str, now: datetime) -> None:
        """An authority has the goods. Only from a hold, where two people wrote down who took them
        and on what paper."""
        self._require("seize", now)
        require_text(hold_id, "a hold")
        if not self._hold.on_hold:
            raise GuardRefusedError("only a parcel on hold is given to an authority")
        after = replace(self._closed("SEIZED"), dispute=None)
        self._commit(now, after, partial(events.ParcelSeized, hold_id=hold_id))

    def decide_claim(self, claim: ApprovedClaim, now: datetime) -> None:
        self._require("decide_claim", now)
        kind = events.ParcelLost if claim.kind == "LOST" else events.ParcelDamaged
        self._commit(
            now,
            replace(self._closed(claim.kind), dispute=None),
            partial(kind, claim_id=claim.claim_id),
        )

    def confirm_handover(self, pair: ConfirmedPair, now: datetime) -> None:
        """Ends the releasing side's liability, in any state. Not in doubt: a no-op."""
        require_aware(now)
        self._require_own(pair.event)
        waiting = self._record.unconfirmed
        same_id = [item for item in waiting if item.handover_id == pair.event.handover_id]
        if not same_id:
            return
        ends = (pair.event.from_holder, pair.event.to_holder)
        handoff = next((i for i in same_id if (i.from_holder, i.to_holder) == ends), None)
        if handoff is None:
            raise DecisionMismatchError("the two halves name different holders")
        if pair.decision.reported_by != "RECEIVING":
            raise DecisionMismatchError("only the receiving side ends the other's liability")
        self._commit(
            now,
            replace(
                self._record, unconfirmed=tuple(item for item in waiting if item is not handoff)
            ),
            partial(
                events.HandoverConfirmed,
                handover_id=handoff.handover_id,
                released_from=handoff.from_holder,
            ),
        )

    def apply_custody(self, accepted: AcceptedCustody, facts: CustodyFacts, now: datetime) -> None:
        """Moves holder, leg and parcel state together. The shared rule has already judged it."""
        require_aware(now)
        event = accepted.event
        self._require_own(event)
        if self._movement_of(event) != accepted.movement:
            raise DecisionMismatchError("the decision is about another movement")
        if event.from_holder != self._record.holder:
            raise StaleDecisionError("the holder changed after the event was judged")
        require_allowed(self._record.status, accepted.movement)
        if facts.decided_by_person and accepted.movement in GIVES_IT_OUT and self.is_on_hold:
            raise ParcelOnHoldError("nobody lets a parcel on hold go")
        change = apply_movement(self._record, accepted, facts, now)
        after = change.after
        received: tuple[UnconfirmedHandoff, ...] = ()
        if accepted.decision.reported_by == "RELEASING" and not facts.decided_by_person:
            received = tuple(
                item for item in self._record.unconfirmed if item.to_holder == event.from_holder
            )
            waiting = tuple(item for item in after.unconfirmed if item not in received)
            after = replace(after, unconfirmed=waiting)
        if facts.arrival is not None and facts.payments.answer_overdue:
            after = replace(after, deadline_paused_since=now)
        moved = partial(
            events.CustodyChanged,
            movement=accepted.movement,
            handover_id=event.handover_id,
            leg_id=moved_leg_id(self._record.route, after.route),
            from_holder=event.from_holder,
            to_holder=event.to_holder,
            names_unknown_leg=event.leg_id is not None and self.leg_kind(event.leg_id) is None,
            unconfirmed=accepted.is_unconfirmed,
            manual=event.kind == "MANUAL",
        )
        confirmed = (
            partial(
                events.HandoverConfirmed,
                handover_id=item.handover_id,
                released_from=item.from_holder,
            )
            for item in received
        )
        self._commit(
            now, after, moved, *change.makers, *confirmed, occurred_at=accepted.effective_at
        )

    def collect_after_cancel(
        self, accepted: AcceptedCustody, return_leg_id: str, now: datetime
    ) -> None:
        """Somebody was taking it in while its seller cancelled. The cancellation stands, whoever
        has the parcel is recorded, and it goes back at no cost to the seller."""
        require_aware(now)
        event, record = accepted.event, self._record
        self._require_own(event)
        if record.status != "CANCELLED" or accepted.movement != "COLLECT":
            raise IllegalParcelTransitionError(record.status, accepted.movement)
        if event.from_holder != record.holder:
            raise StaleDecisionError("the holder changed after the event was judged")
        taker, seller = event.to_holder, Place("SELLER", record.seller_organisation_id)
        start = Place("LOCATION", taker.id) if taker.kind == "LOCATION" else seller
        free = Money.zero(record.price.total.currency)
        route = record.route.sent_back(LegPlan(return_leg_id, "RETURN", start, seller, free))
        if taker.kind == "RIDER":
            route = route.picked_up(taker.id, return_leg_id, accepted.effective_at)
        after = replace(record, status="RETURNING", holder=taker, route=route)
        moved = partial(
            events.CustodyChanged,
            movement=accepted.movement,
            handover_id=event.handover_id,
            leg_id=moved_leg_id(record.route, route),
            from_holder=event.from_holder,
            to_holder=taker,
            names_unknown_leg=False,
            unconfirmed=False,
            manual=event.kind == "MANUAL",
        )
        planned = partial(
            events.ReturnPlanned, leg_id=return_leg_id, reason="COLLECTED_AFTER_CANCEL"
        )
        self._commit(
            now,
            after,
            moved,
            planned,
            partial(events.ParcelReturning),
            occurred_at=accepted.effective_at,
        )

    def _require(self, command: CommandName, now: datetime) -> None:
        require_aware(now)
        require_allowed(self._record.status, command)
        self._require_no_hold(command)

    def _require_waiting(self, now: datetime) -> None:
        """Time that is owed to the recipient is given during a hold too."""
        require_aware(now)
        require_allowed(self._record.status, "extend_deadline")

    def _require_no_hold(self, command: CommandName) -> None:
        """What a device reports is applied all the same: the record says where the parcel is."""
        if self.is_on_hold and command not in ALSO_ON_HOLD:
            raise ParcelOnHoldError(f"{command} waits until the hold ends")

    def _require_own(self, event: CustodyEvent) -> None:
        if event.parcel_id != self._record.id:
            raise DecisionMismatchError("the event is about another parcel")

    def _commit(
        self,
        now: datetime,
        after: ParcelRecord,
        *makers: EventMaker,
        occurred_at: datetime | None = None,
    ) -> None:
        after = replace(after, version=self._record.version + 1)
        if not after.has_a_deadline:
            after = replace(after, deadline_paused_since=None)
        after.verify()
        header = events.EventHeader(
            parcel_id=after.id,
            parcel_version=after.version,
            from_status=self._record.status,
            to_status=after.status,
            occurred_at=occurred_at or now,
            recorded_at=now,
        )
        about_legs = leg_events(self._record.route, after.route)
        made = [make(header=header) for make in (*makers, *about_legs)]
        self._record = after
        self._events.extend(made)


def _assigned(leg_id: str, carrier: Carrier) -> EventMaker:
    return partial(
        events.LegAssigned,
        leg_id=leg_id,
        carrier_organisation_id=carrier.organisation_id,
        rider_id=carrier.rider_id,
    )


def _require_carrier(carrier: Carrier) -> None:
    if carrier == Carrier():
        raise InvalidParcelDataError("a leg is assigned to a carrier or a rider")


def _require_currency(amount: Money, currency: str) -> None:
    if amount.currency != currency:
        raise InvalidParcelDataError("every amount on a parcel is in one currency")


def _require_payable_at(destination: Destination, expected_on_delivery: Money) -> None:
    if destination.kind == "LOCKER" and not expected_on_delivery.is_zero:
        raise InvalidParcelDataError("pay on delivery is not possible at a locker")
