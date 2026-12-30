"""What each accepted custody movement does to a parcel. Pure functions over its record."""

from collections.abc import Callable, Mapping
from dataclasses import dataclass, replace
from datetime import datetime, timedelta
from functools import partial
from types import MappingProxyType
from typing import TypeVar

from app.features.parcels.domain import events
from app.features.parcels.domain.errors import (
    ApprovalMissingError,
    ContentsNotSeenError,
    DoorEvidenceError,
    MissingFactError,
    UnknownLegError,
    WrongPartyError,
)
from app.features.parcels.domain.events import EventMaker
from app.features.parcels.domain.facts import AcceptedCustody, Arrival, CustodyFacts
from app.features.parcels.domain.record import (
    DeliveryRecord,
    Dispute,
    DisputedArrival,
    ParcelRecord,
    UnconfirmedHandoff,
)
from app.features.parcels.domain.values import Place
from easylocker_rules import Holder
from easylocker_rules.custody import MovementKind

_Fact = TypeVar("_Fact")


@dataclass(frozen=True)
class Change:
    after: ParcelRecord
    makers: tuple[EventMaker, ...] = ()


@dataclass(frozen=True)
class Movement:
    """`moved` is the parcel with the new holder and legs, its state still as it was."""

    before: ParcelRecord
    moved: ParcelRecord
    accepted: AcceptedCustody
    facts: CustodyFacts
    now: datetime

    @property
    def to(self) -> Holder:
        return self.accepted.event.to_holder

    @property
    def leg_id(self) -> str | None:
        return self.accepted.event.leg_id

    @property
    def at(self) -> datetime:
        return self.accepted.effective_at


def apply_movement(
    before: ParcelRecord, accepted: AcceptedCustody, facts: CustodyFacts, now: datetime
) -> Change:
    moved = _with_new_holder(before, accepted, now)
    return _MOVEMENTS[accepted.movement](Movement(before, moved, accepted, facts, now))


def is_arrival(record: ParcelRecord, movement: MovementKind, to: Holder) -> bool:
    """Whether applying this movement needs an `Arrival`."""
    if movement == "DEPOSIT":
        return True
    if movement not in ("COLLECT", "TRANSFER") or not _is_destination_point(record, to):
        return False
    if record.route.open_return_leg is not None:
        return False
    state = record.dispute.resume_status if record.dispute else record.status
    return state not in ("EXPIRED", "RETURNING")


def arrived_at_point(record: ParcelRecord, location_id: str, arrival: Arrival | None) -> Change:
    arrival = _supplied(arrival, "arrival")
    return Change(
        replace(_waiting(record, arrival), status="AT_POINT"),
        (point_event(location_id, arrival.pickup_deadline, not arrival.capacity_reserved),),
    )


def point_event(location_id: str, pickup_deadline: datetime, over_capacity: bool) -> EventMaker:
    return partial(
        events.ParcelAtPoint,
        location_id=location_id,
        pickup_deadline=pickup_deadline,
        over_capacity=over_capacity,
    )


def _with_new_holder(
    record: ParcelRecord, accepted: AcceptedCustody, now: datetime
) -> ParcelRecord:
    event = accepted.event
    waiting = record.unconfirmed
    if accepted.is_unconfirmed:
        waiting += (UnconfirmedHandoff(event.handover_id, event.from_holder, event.to_holder, now),)
    route, to, at = record.route, event.to_holder, accepted.effective_at
    if to.kind == "RIDER":
        route = route.picked_up(to.id, event.leg_id, at)
    elif to.kind == "LOCATION":
        route = route.reached(Place("LOCATION", to.id), event.leg_id, at)
    return replace(record, holder=to, unconfirmed=waiting, route=route)


def _collect(move: Movement) -> Change:
    move.facts.payments.require_collectable()
    before = move.before
    if not before.acceptance.may_be_collected_by(move.to, before.destination):
        _require_a_decision(move)
    makers: tuple[EventMaker, ...] = (partial(events.ParcelCollected),)
    if move.before.status == "BOOKED":
        makers = (partial(events.ParcelReady), *makers)
    if _is_destination_point(move.moved, move.to):
        arrived = arrived_at_point(move.moved, move.to.id, move.facts.arrival)
        return Change(arrived.after, makers + arrived.makers)
    return Change(replace(move.moved, status="IN_TRANSIT"), makers)


def _transfer(move: Movement) -> Change:
    moved, dispute = move.moved, move.moved.dispute
    if moved.status in ("EXPIRED", "RETURNING"):
        return Change(moved)
    if dispute is None:
        return _landed(move)
    if dispute.resume_status == "EXPIRED":
        return Change(moved)
    landed = _landed(move).after
    arrival = None
    if landed.status == "AT_POINT":
        over_capacity = not _supplied(move.facts.arrival, "arrival").capacity_reserved
        arrival = DisputedArrival(move.now, over_capacity)
    held = replace(dispute, resume_status=landed.status, arrival=arrival)
    return Change(replace(landed, status="DISPUTED", dispute=held))


def _landed(move: Movement) -> Change:
    moved, to = move.moved, move.to
    if _is_destination_point(moved, to):
        if moved.route.open_return_leg is not None:
            back = replace(moved, status="RETURNING", pickup_deadline=None)
            return Change(back, (partial(events.ParcelReturning),))
        return arrived_at_point(moved, to.id, move.facts.arrival)
    left = replace(moved, pickup_deadline=None)
    if to.kind == "RIDER":
        makers = () if moved.status == "IN_TRANSIT" else (partial(events.ParcelInTransit),)
        return Change(replace(left, status="IN_TRANSIT"), makers)
    return Change(replace(left, status="AT_HUB"), (partial(events.ParcelAtHub, location_id=to.id),))


def _deposit(move: Movement) -> Change:
    door = move.facts.door
    if door is None:
        raise DoorEvidenceError("no door events were reported for the deposit")
    door.require_deposit_into(move.to.id)
    if not move.moved.destination.is_locker(door.location_id):
        raise DoorEvidenceError("this locker is not the parcel's destination")
    arrival = _supplied(move.facts.arrival, "arrival")
    route = move.moved.route.reached(move.moved.destination.place, move.leg_id, move.at)
    return Change(
        replace(_waiting(move.moved, arrival), status="IN_LOCKER", route=route),
        (
            partial(
                events.ParcelInLocker,
                location_id=door.location_id,
                compartment_id=door.compartment_id,
                pickup_deadline=arrival.pickup_deadline,
            ),
        ),
    )


def _handover(move: Movement) -> Change:
    moved = move.moved
    if move.to.id != moved.id:
        raise WrongPartyError("the recipient is not this parcel's")
    move.facts.payments.require_releasable(moved.expected_on_delivery)
    if not moved.acceptance.may_be_released_by(move.before.holder, moved.destination):
        _require_a_decision(move)
    route = moved.route
    if moved.destination.kind == "DOOR":
        route = route.reached(moved.destination.place, move.leg_id, move.at)
    delivery = DeliveryRecord(
        device_id=move.accepted.device_id,
        from_holder=move.accepted.event.from_holder,
        delivered_at=move.at,
        status_before=move.before.status,
    )
    return Change(
        replace(moved, status="DELIVERED", route=route.abandoned("DELIVERED"), delivery=delivery),
        (partial(events.ParcelDelivered, handover_id=move.accepted.event.handover_id),),
    )


def _put_back(move: Movement) -> Change:
    delivery = _supplied(move.moved.delivery, "delivery")
    if move.to != delivery.from_holder:
        raise WrongPartyError("a parcel is put back where it was handed over")
    if move.to.kind == "COMPARTMENT":
        if move.facts.door is None:
            raise DoorEvidenceError("no door events were reported for the return of the item")
        move.facts.door.require_put_back_into(move.to.id)
    at_a_door = move.to.kind == "RIDER"
    resumes_as = "IN_TRANSIT" if at_a_door else delivery.status_before
    dispute = Dispute("PUT_BACK", None, move.now, resumes_as)
    return Change(
        replace(move.moved, status="DISPUTED", delivery=None, dispute=dispute),
        (partial(events.ParcelDisputed, reason="PUT_BACK", case_id=None),),
    )


def _return(move: Movement) -> Change:
    """Any return leg of the parcel will do: the rider may not know theirs was replaced."""
    _require_return_leg(move.before)
    if move.leg_id is None or move.before.route.leg(move.leg_id).kind != "RETURN":
        raise UnknownLegError("the event does not name a return leg")
    makers: list[EventMaker] = []
    dispute = move.moved.dispute
    if dispute is not None:
        makers.append(
            partial(events.DisputeOvertakenByReturn, reason=dispute.reason, case_id=dispute.case_id)
        )
    if move.moved.status != "RETURNING":
        makers.append(partial(events.ParcelReturning))
    after = replace(move.moved, status="RETURNING", dispute=None, in_custody_since=None)
    return Change(after, tuple(makers))


def _return_handover(move: Movement) -> Change:
    _require_return_leg(move.before)
    if move.to.id != move.moved.seller_organisation_id:
        raise WrongPartyError("a return ends at the parcel's own seller")
    route = move.moved.route.reached(Place("SELLER", move.to.id), move.leg_id, move.at)
    return Change(
        replace(move.moved, status="RETURNED", route=route, returned_at=move.at),
        (partial(events.ParcelReturned),),
    )


def _take_custody(move: Movement) -> Change:
    approval = move.facts.approval
    if approval is None:
        raise ApprovalMissingError("two approvers and a reason are needed")
    return Change(
        replace(
            move.moved,
            status="IN_CUSTODY",
            in_custody_since=move.now,
            custody_approval=approval,
            route=move.moved.route.abandoned("IN_CUSTODY"),
        ),
        (
            partial(
                events.ParcelInCustody,
                first_approver_id=approval.first_approver_id,
                second_approver_id=approval.second_approver_id,
                reason=approval.reason,
            ),
        ),
    )


def _is_destination_point(record: ParcelRecord, to: Holder) -> bool:
    return to.kind == "LOCATION" and record.destination.is_point(to.id)


def _require_a_decision(move: Movement) -> None:
    if not move.facts.decided_by_person:
        raise ContentsNotSeenError("a first parcel did not pass its staffed point")


def _require_return_leg(record: ParcelRecord) -> None:
    if record.route.open_return_leg is None:
        raise UnknownLegError("no return leg is planned")


def _waiting(record: ParcelRecord, arrival: Arrival) -> ParcelRecord:
    return replace(
        record,
        pickup_deadline=arrival.pickup_deadline,
        deadline_paused=timedelta(0),
        deadline_paused_since=None,
        deadline_extensions=0,
    )


def _supplied(fact: _Fact | None, name: str) -> _Fact:
    if fact is None:
        raise MissingFactError(name)
    return fact


_MOVEMENTS: Mapping[MovementKind, Callable[[Movement], Change]] = MappingProxyType(
    {
        "COLLECT": _collect,
        "TRANSFER": _transfer,
        "DEPOSIT": _deposit,
        "HANDOVER": _handover,
        "PUT_BACK": _put_back,
        "RETURN": _return,
        "RETURN_HANDOVER": _return_handover,
        "TAKE_CUSTODY": _take_custody,
    }
)
