from collections.abc import Callable, Mapping
from dataclasses import dataclass, replace
from datetime import datetime, timedelta, timezone
from functools import partial
from types import MappingProxyType
from typing import Protocol, TypeVar

from app.features.parcels.domain import events
from app.features.parcels.domain.errors import (
    AttemptsRemainingError,
    CustodyMismatchError,
    DeadlineNotReachedError,
    DisposalNotAllowedError,
    DoorEvidenceError,
    ExtensionRefusedError,
    FinalLegStartedError,
    GuardRefusedError,
    HandoverInProgressError,
    InvalidParcelDataError,
    MissingFactError,
    NoCapacityError,
    PaymentOutstandingError,
    UnknownLegError,
)
from app.features.parcels.domain.facts import (
    AcceptedCustody,
    ApprovedClaim,
    Arrival,
    AttemptFailure,
    ConfirmedPair,
    CustodyFacts,
    DisposalRule,
    DisputeReason,
    DualApproval,
    ExpiryCheck,
    ExtensionTerms,
    FeeSettlement,
    PaymentFacts,
    RecipientConsent,
    RedirectOffer,
)
from app.features.parcels.domain.legs import Carrier, Route
from app.features.parcels.domain.money import Money
from app.features.parcels.domain.quote import ChosenOption, LegPlan, require_fit
from app.features.parcels.domain.record import (
    BookedVia,
    DeliveryRecord,
    Dispute,
    ParcelRecord,
    UnconfirmedHandoff,
)
from app.features.parcels.domain.transitions import CommandName, require_allowed
from app.features.parcels.domain.values import (
    ConfirmedPhone,
    DeclaredContents,
    Place,
    RecipientSnapshot,
    TrackingNumber,
    require_aware,
    require_text,
)
from easylocker_rules import Delivery, Holder, ParcelSize
from easylocker_rules import Parcel as CustodyParcel
from easylocker_rules.custody import MovementKind, ParcelState

_EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)

_Fact = TypeVar("_Fact")


class EventMaker(Protocol):
    def __call__(self, *, header: events.EventHeader) -> events.ParcelEvent: ...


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


@dataclass(frozen=True)
class _Change:
    after: ParcelRecord
    makers: tuple[EventMaker, ...] = ()


@dataclass(frozen=True)
class _Applying:
    accepted: AcceptedCustody
    facts: CustodyFacts
    now: datetime


class Parcel:
    """State lives in one frozen record, so a refused command leaves nothing half changed."""

    def __init__(self, record: ParcelRecord) -> None:
        record.verify()
        self._record = record
        self._events: list[events.ParcelEvent] = []

    @classmethod
    def book(cls, booking: Booking, now: datetime) -> "Parcel":
        require_aware(now)
        require_text(booking.parcel_id, "a parcel id")
        booking.option.require_usable(booking.size, now)
        seller = Place("SELLER", booking.seller_organisation_id)
        if booking.option.legs[0].from_place != seller:
            raise InvalidParcelDataError("the route starts at another seller")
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
                option=booking.option,
                destination=booking.option.destination,
                expected_on_delivery=booking.expected_on_delivery,
                status="BOOKED",
                holder=Holder("SELLER", booking.seller_organisation_id),
                route=Route.planned(booking.option.legs),
            )
        )
        parcel._events.append(
            events.ParcelBooked(
                header=events.EventHeader(booking.parcel_id, 1, None, "BOOKED", now, now),
                tracking_number=booking.tracking_number.value,
                seller_organisation_id=booking.seller_organisation_id,
                service=booking.option.service,
                destination_kind=booking.option.destination.kind,
            )
        )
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

    def confirm_fee(self, settlement: FeeSettlement, now: datetime) -> None:
        self._require("confirm_fee")
        if not settlement.amount.covers(self._record.option.platform_fee):
            raise PaymentOutstandingError("platform fee")
        self._commit(now, replace(self._record, status="READY"), partial(events.ParcelReady))

    def cancel(self, reason: str, now: datetime) -> None:
        self._require("cancel")
        require_text(reason, "a reason")
        self._commit(now, self._cancelled(), partial(events.ParcelCancelled, reason=reason))

    def recipient_refuse(self, now: datetime) -> None:
        self._require("recipient_refuse")
        self._commit(now, self._cancelled(), partial(events.ParcelRefusedBeforeDispatch))

    def _cancelled(self) -> ParcelRecord:
        route = self._record.route.abandoned("CANCELLED")
        return replace(self._record, status="CANCELLED", route=route)

    def correct_recipient_phone(self, phone: ConfirmedPhone, now: datetime) -> None:
        self._require("correct_recipient_phone")
        if self._record.route.final_leg_has_started:
            raise FinalLegStartedError("the final leg has started")
        recipient = replace(self._record.recipient, phone=phone)
        self._commit(
            now,
            replace(self._record, recipient=recipient),
            partial(events.RecipientPhoneCorrected),
        )

    def assign_leg(self, leg_id: str, carrier: Carrier, now: datetime) -> None:
        self._require("assign_leg")
        if carrier == Carrier():
            raise InvalidParcelDataError("a leg is assigned to a carrier or a rider")
        self._commit(
            now,
            replace(self._record, route=self._record.route.assign(leg_id, carrier)),
            partial(
                events.LegAssigned,
                leg_id=leg_id,
                carrier_organisation_id=carrier.organisation_id,
                rider_id=carrier.rider_id,
            ),
        )

    def fail_leg(self, leg_id: str, reason: str, replacement_leg_id: str, now: datetime) -> None:
        """A failed leg is always replanned, so the parcel keeps a route to its destination."""
        self._require("fail_leg")
        route = self._record.route.replace_failed(leg_id, reason, replacement_leg_id)
        self._commit(
            now,
            replace(self._record, route=route),
            partial(
                events.LegFailed,
                leg_id=leg_id,
                replacement_leg_id=replacement_leg_id,
                reason=reason,
            ),
        )

    def start_final_leg(self, now: datetime) -> None:
        self._require("start_final_leg")
        if self._record.destination.kind != "DOOR":
            raise GuardRefusedError("only a door delivery goes out for delivery")
        if self._record.holder.kind != "RIDER":
            raise GuardRefusedError("no rider holds the parcel")
        route = self._record.route.start_final_leg(self._record.holder.id, now)
        leg_id = route.open_legs[0].id
        self._commit(
            now,
            replace(self._record, status="OUT_FOR_DELIVERY", route=route),
            partial(events.ParcelOutForDelivery, leg_id=leg_id),
        )

    def record_failed_attempt(self, reason: AttemptFailure, now: datetime) -> None:
        self._require("record_failed_attempt")
        require_text(reason, "a reason")
        attempts = self._record.failed_attempts + 1
        self._commit(
            now,
            replace(self._record, status="IN_TRANSIT", failed_attempts=attempts),
            partial(events.DeliveryAttemptFailed, reason=reason, attempts=attempts),
        )

    def redirect(self, offer: RedirectOffer, consent: RecipientConsent, now: datetime) -> None:
        self._require("redirect")
        if self._record.route.open_return_leg is not None:
            raise GuardRefusedError("the parcel is already going back to the seller")
        if not offer.has_capacity:
            raise NoCapacityError("the new destination has no capacity")
        require_fit(self._record.size, offer.size_limit)
        self._commit(
            now,
            replace(
                self._record,
                destination=offer.destination,
                route=self._record.route.redirected(offer.final_leg),
                redirect_consent_at=consent.given_at,
            ),
            partial(
                events.ParcelRedirected,
                destination_kind=offer.destination.kind,
                consent_record_id=consent.record_id,
            ),
        )

    def open_dispute(self, case_id: str, reason: DisputeReason, now: datetime) -> None:
        self._require("open_dispute")
        require_text(case_id, "a case id")
        dispute = Dispute(reason, case_id, now, resume_status=self._record.status)
        self._commit(
            now,
            replace(self._record, status="DISPUTED", dispute=dispute),
            partial(events.ParcelDisputed, reason=reason, case_id=case_id),
        )

    def resolve_dispute_and_resume(self, case_id: str, now: datetime) -> None:
        """The pickup deadline moves by the time the parcel was held as evidence."""
        dispute = self._disputed_in(case_id)
        deadline = self._record.pickup_deadline
        held_for = max(now - dispute.opened_at, timedelta(0))
        self._commit(
            now,
            replace(
                self._record,
                status=dispute.resume_status,
                dispute=None,
                pickup_deadline=None if deadline is None else deadline + held_for,
            ),
            partial(events.DisputeResolved, case_id=case_id),
        )

    def resolve_dispute_with_return(self, case_id: str, return_leg: LegPlan, now: datetime) -> None:
        self._disputed_in(case_id)
        self._commit(
            now,
            replace(
                self._record,
                status="RETURNING",
                dispute=None,
                route=self._sent_back(return_leg),
            ),
            partial(events.DisputeResolved, case_id=case_id),
            partial(events.ReturnPlanned, leg_id=return_leg.id),
            partial(events.ParcelReturning),
        )

    def _disputed_in(self, case_id: str) -> Dispute:
        self._require("resolve_dispute")
        require_text(case_id, "a case id")
        dispute = self._record.dispute
        if dispute is None or dispute.case_id not in (None, case_id):
            raise GuardRefusedError("the dispute belongs to another case")
        return dispute

    def expire(self, check: ExpiryCheck, now: datetime) -> None:
        self._require("expire")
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
        self._require("extend_deadline")
        if by <= timedelta(0):
            raise InvalidParcelDataError("an extension must be longer than zero")
        if not terms.has_space:
            raise ExtensionRefusedError("the location has no space")
        if self._record.deadline_extensions >= terms.max_extensions:
            raise ExtensionRefusedError("the extension limit is reached")
        deadline = self._pickup_deadline() + by
        if deadline + self._record.deadline_paused <= now:
            raise ExtensionRefusedError("the extended deadline would already have passed")
        self._commit(
            now,
            replace(
                self._record,
                pickup_deadline=deadline,
                deadline_extensions=self._record.deadline_extensions + 1,
            ),
            partial(events.DeadlineExtended, pickup_deadline=deadline),
        )

    def _pickup_deadline(self) -> datetime:
        if self._record.pickup_deadline is None:
            raise MissingFactError("pickup deadline")
        return self._record.pickup_deadline

    def plan_return(self, return_leg: LegPlan, attempt_limit: int, now: datetime) -> None:
        """Plans the way back. The state changes when a RETURN is applied on that leg."""
        self._require("plan_return")
        if attempt_limit < 1:
            raise InvalidParcelDataError("an attempt limit starts at 1")
        on_the_way = self._record.status in ("IN_TRANSIT", "AT_HUB")
        if on_the_way and self._record.failed_attempts < attempt_limit:
            raise AttemptsRemainingError("delivery attempts remain")
        self._commit(
            now,
            replace(self._record, route=self._sent_back(return_leg)),
            partial(events.ReturnPlanned, leg_id=return_leg.id),
        )

    def _sent_back(self, return_leg: LegPlan) -> Route:
        if return_leg.to_place != Place("SELLER", self._record.seller_organisation_id):
            raise InvalidParcelDataError("a return ends at the parcel's own seller")
        return self._record.route.sent_back(return_leg)

    def dispose(self, rule: DisposalRule | None, approval: DualApproval, now: datetime) -> None:
        self._require("dispose")
        if rule is None:
            raise DisposalNotAllowedError("no disposal rule is configured for the country")
        since = self._record.in_custody_since
        if since is None or now < since + rule.storage_period:
            raise DisposalNotAllowedError("the storage period has not elapsed")
        self._commit(
            now,
            replace(
                self._record, status="DISPOSED", route=self._record.route.abandoned("DISPOSED")
            ),
            partial(events.ParcelDisposed, country=rule.country, **vars(approval)),
        )

    def decide_claim(self, claim: ApprovedClaim, now: datetime) -> None:
        self._require("decide_claim")
        kind = events.ParcelLost if claim.kind == "LOST" else events.ParcelDamaged
        self._commit(
            now,
            replace(
                self._record,
                status=claim.kind,
                dispute=None,
                route=self._record.route.abandoned(claim.kind),
            ),
            partial(kind, claim_id=claim.claim_id),
        )

    def confirm_handover(self, pair: ConfirmedPair, now: datetime) -> None:
        """Ends the releasing side's liability, in any state. Not in doubt: a no-op."""
        self._require_own(pair.event.parcel_id)
        waiting = self._record.unconfirmed
        same_id = [item for item in waiting if item.handover_id == pair.event.handover_id]
        if not same_id:
            return
        ends = (pair.event.from_holder, pair.event.to_holder)
        handoff = next((i for i in same_id if (i.from_holder, i.to_holder) == ends), None)
        if handoff is None:
            raise CustodyMismatchError("the two halves name different holders")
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
        event = accepted.event
        self._require_own(event.parcel_id)
        require_allowed(self._record.status, accepted.movement)
        if event.from_holder != self._record.holder:
            raise CustodyMismatchError("the holder changed after the event was judged")
        change = _MOVEMENTS[accepted.movement](
            self, self._moved(accepted, now), _Applying(accepted, facts, now)
        )
        moved = partial(
            events.CustodyChanged,
            movement=accepted.movement,
            handover_id=event.handover_id,
            leg_id=event.leg_id,
            from_holder=event.from_holder,
            to_holder=event.to_holder,
            unconfirmed=accepted.is_unconfirmed,
            manual=event.kind == "MANUAL",
        )
        self._commit(now, change.after, moved, *change.makers, occurred_at=accepted.effective_at)

    def _moved(self, accepted: AcceptedCustody, now: datetime) -> ParcelRecord:
        event = accepted.event
        waiting = self._record.unconfirmed
        if accepted.is_unconfirmed:
            waiting += (
                UnconfirmedHandoff(event.handover_id, event.from_holder, event.to_holder, now),
            )
        route, to, at = self._record.route, event.to_holder, accepted.effective_at
        if to.kind == "RIDER":
            route = route.picked_up(to.id, event.leg_id, at)
        elif to.kind == "LOCATION":
            route = route.reached(Place("LOCATION", to.id), event.leg_id, at)
        return replace(self._record, holder=to, unconfirmed=waiting, route=route)

    def _collect(self, moved: ParcelRecord, applying: _Applying) -> _Change:
        applying.facts.payments.require_collectable()
        makers: tuple[EventMaker, ...] = (partial(events.ParcelCollected),)
        if self._record.status == "BOOKED":
            makers = (partial(events.ParcelReady), *makers)
        to = applying.accepted.event.to_holder
        if to.kind == "LOCATION" and moved.destination.is_point(to.id):
            arrived = self._at_point(moved, to.id, applying)
            return _Change(arrived.after, makers + arrived.makers)
        return _Change(replace(moved, status="IN_TRANSIT"), makers)

    def _transfer(self, moved: ParcelRecord, applying: _Applying) -> _Change:
        if moved.status in ("EXPIRED", "RETURNING"):
            return _Change(moved)
        dispute = moved.dispute
        if dispute is None:
            return self._landed(moved, applying.accepted.event.to_holder, applying)
        if dispute.resume_status == "EXPIRED":
            return _Change(moved)
        landed = self._landed(moved, applying.accepted.event.to_holder, applying).after
        held = replace(dispute, resume_status=landed.status)
        return _Change(replace(landed, status="DISPUTED", dispute=held))

    def _landed(self, moved: ParcelRecord, to: Holder, applying: _Applying) -> _Change:
        if to.kind == "RIDER":
            makers = () if moved.status == "IN_TRANSIT" else (partial(events.ParcelInTransit),)
            return _Change(replace(moved, status="IN_TRANSIT", pickup_deadline=None), makers)
        if moved.destination.is_point(to.id):
            return self._at_point(moved, to.id, applying)
        return _Change(
            replace(moved, status="AT_HUB", pickup_deadline=None),
            (partial(events.ParcelAtHub, location_id=to.id),),
        )

    def _at_point(self, moved: ParcelRecord, location_id: str, applying: _Applying) -> _Change:
        arrival = _supplied(applying.facts.arrival, "arrival")
        return _Change(
            replace(_waiting(moved, arrival), status="AT_POINT"),
            (
                partial(
                    events.ParcelAtPoint,
                    location_id=location_id,
                    pickup_deadline=arrival.pickup_deadline,
                    over_capacity=not arrival.capacity_reserved,
                ),
            ),
        )

    def _deposit(self, moved: ParcelRecord, applying: _Applying) -> _Change:
        door = _supplied(applying.facts.door, "door report")
        door.require_deposit_into(applying.accepted.event.to_holder.id)
        if not moved.destination.is_locker(door.location_id):
            raise DoorEvidenceError("this locker is not the parcel's destination")
        route = moved.route.reached(
            moved.destination.place, applying.accepted.event.leg_id, applying.accepted.effective_at
        )
        moved = replace(moved, route=route)
        if moved.status == "EXPIRED":
            return _Change(moved)
        arrival = _supplied(applying.facts.arrival, "arrival")
        return _Change(
            replace(_waiting(moved, arrival), status="IN_LOCKER"),
            (
                partial(
                    events.ParcelInLocker,
                    location_id=door.location_id,
                    compartment_id=door.compartment_id,
                    pickup_deadline=arrival.pickup_deadline,
                ),
            ),
        )

    def _handover(self, moved: ParcelRecord, applying: _Applying) -> _Change:
        accepted = applying.accepted
        applying.facts.payments.require_releasable(moved.expected_on_delivery)
        route = moved.route
        if moved.destination.kind == "DOOR":
            route = route.reached(
                moved.destination.place,
                accepted.event.leg_id,
                accepted.effective_at,
            )
        delivery = DeliveryRecord(
            device_id=accepted.device_id,
            from_holder=accepted.event.from_holder,
            delivered_at=accepted.effective_at,
            status_before=self._record.status,
        )
        return _Change(
            replace(
                moved,
                status="DELIVERED",
                route=route.abandoned("DELIVERED"),
                delivery=delivery,
            ),
            (partial(events.ParcelDelivered, handover_id=accepted.event.handover_id),),
        )

    def _put_back(self, moved: ParcelRecord, applying: _Applying) -> _Change:
        delivery = _supplied(moved.delivery, "delivery")
        to = applying.accepted.event.to_holder
        if to != delivery.from_holder:
            raise CustodyMismatchError("a parcel is put back where it was handed over")
        if to.kind == "COMPARTMENT":
            _supplied(applying.facts.door, "door report").require_put_back_into(to.id)
        dispute = Dispute("PUT_BACK", None, applying.accepted.effective_at, delivery.status_before)
        return _Change(
            replace(moved, status="DISPUTED", delivery=None, dispute=dispute),
            (partial(events.ParcelDisputed, reason="PUT_BACK", case_id=None),),
        )

    def _return(self, moved: ParcelRecord, applying: _Applying) -> _Change:
        planned = self._require_return_leg()
        if applying.accepted.event.leg_id != planned:
            raise UnknownLegError("the event does not name the open return leg")
        makers = () if moved.status == "RETURNING" else (partial(events.ParcelReturning),)
        return _Change(
            replace(moved, status="RETURNING", dispute=None, in_custody_since=None), makers
        )

    def _return_handover(self, moved: ParcelRecord, applying: _Applying) -> _Change:
        self._require_return_leg()
        seller = Holder("SELLER", moved.seller_organisation_id)
        if applying.accepted.event.to_holder != seller:
            raise CustodyMismatchError("a return ends at the parcel's own seller")
        at = applying.accepted.effective_at
        route = moved.route.reached(Place("SELLER", seller.id), applying.accepted.event.leg_id, at)
        return _Change(
            replace(moved, status="RETURNED", route=route, returned_at=at),
            (partial(events.ParcelReturned),),
        )

    def _require_return_leg(self) -> str:
        leg = self._record.route.open_return_leg
        if leg is None:
            raise UnknownLegError("no return leg is planned")
        return leg.id

    def _take_custody(self, moved: ParcelRecord, applying: _Applying) -> _Change:
        approval = _supplied(applying.facts.approval, "two approvers and a reason")
        return _Change(
            replace(
                moved,
                status="IN_CUSTODY",
                in_custody_since=applying.now,
                route=moved.route.abandoned("IN_CUSTODY"),
            ),
            (partial(events.ParcelInCustody, **vars(approval)),),
        )

    def _require(self, command: CommandName) -> None:
        require_allowed(self._record.status, command)

    def _require_own(self, parcel_id: str) -> None:
        if parcel_id != self._record.id:
            raise CustodyMismatchError("the event is about another parcel")

    def _commit(
        self,
        now: datetime,
        after: ParcelRecord,
        *makers: EventMaker,
        occurred_at: datetime | None = None,
    ) -> None:
        after = replace(after, version=self._record.version + 1)
        after.verify()
        header = events.EventHeader(
            parcel_id=after.id,
            parcel_version=after.version,
            from_status=self._record.status,
            to_status=after.status,
            occurred_at=occurred_at or now,
            recorded_at=now,
        )
        made = [make(header=header) for make in makers]
        self._record = after
        self._events.extend(made)


def _waiting(moved: ParcelRecord, arrival: Arrival) -> ParcelRecord:
    return replace(
        moved,
        pickup_deadline=arrival.pickup_deadline,
        deadline_paused=timedelta(0),
        deadline_extensions=0,
    )


def _supplied(fact: _Fact | None, name: str) -> _Fact:
    if fact is None:
        raise MissingFactError(name)
    return fact


_Movement = Callable[[Parcel, ParcelRecord, _Applying], _Change]

_MOVEMENTS: Mapping[MovementKind, _Movement] = MappingProxyType(
    {
        "COLLECT": Parcel._collect,
        "TRANSFER": Parcel._transfer,
        "DEPOSIT": Parcel._deposit,
        "HANDOVER": Parcel._handover,
        "PUT_BACK": Parcel._put_back,
        "RETURN": Parcel._return,
        "RETURN_HANDOVER": Parcel._return_handover,
        "TAKE_CUSTODY": Parcel._take_custody,
    }
)
