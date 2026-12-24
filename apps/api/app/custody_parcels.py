"""Joins the custody applier to the parcel aggregate. It lives outside both features, because
neither may know the other's domain."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import NoReturn, Protocol, get_args
from uuid import UUID

from sqlalchemy.orm import Session

from app.features.custody.ports import ApplyFaultError, Evidence, MovementRefusedError
from app.features.parcels.domain.custody_failures import StoreConflict, after_failure
from app.features.parcels.domain.errors import ParcelError
from app.features.parcels.domain.facts import (
    AcceptedCustody,
    ApprovalReason,
    Arrival,
    ConfirmedPair,
    CustodyFacts,
    DoorReport,
    DualApproval,
    PaymentFacts,
)
from app.features.parcels.domain.parcel import Parcel
from app.features.parcels.ports import ParcelPayments, ParcelRepository
from app.features.parcels.wiring import journal, parcels
from app.shared.uow import UnitOfWork
from easylocker_rules import CustodyEvent, Decision, Holder
from easylocker_rules import Parcel as RuleParcel
from easylocker_rules.custody import LegKind


class Places(Protocol):
    def arrive(self, parcel_id: UUID, location_id: UUID, at: datetime) -> Arrival:
        """Turns the reservation into an occupied place, and says until when it may wait. It never
        refuses: the parcel is already there."""

    def leave(self, parcel_id: UUID) -> None:
        """Harmless when nothing is held."""


class CompartmentSites(Protocol):
    def location_of(self, compartment_id: str) -> str | None: ...

    def is_reserved_for(self, compartment_id: str, parcel_id: str) -> bool: ...


class Approvers(Protocol):
    def are_staff(self, person_ids: tuple[str, ...], organisation_id: str) -> bool:
        """Whether every one of them may act for the operator today."""


@dataclass(frozen=True)
class ParcelFacts:
    payments: Callable[[Session], ParcelPayments]
    places: Callable[[Session], Places]
    sites: Callable[[Session], CompartmentSites]
    approvers: Callable[[Session], Approvers]


class ParcelsForCustody:
    def __init__(self, uow: UnitOfWork, facts: ParcelFacts) -> None:
        self._uow = uow
        self._facts = facts

    def lock(self, parcel_id: UUID) -> "ParcelInHand | None":
        saved = parcels(self._uow)
        parcel = saved.get_for_custody(parcel_id)
        if parcel is None:
            return None
        payments = self._facts.payments(self._uow.session).facts_for(parcel.id)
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
    ) -> None:
        places = self._facts.places(self._uow.session)
        if event.from_holder.kind in ("LOCATION", "COMPARTMENT"):
            places.leave(UUID(self._parcel.id))
        try:
            accepted = AcceptedCustody(event, decision, str(device_id), effective_at)
            facts = CustodyFacts(
                self._payments,
                arrival=self._arrival(places, event, effective_at),
                door=self._door(evidence),
                approval=self._approval(event, evidence),
            )
            self._parcel.apply_custody(accepted, facts, self._uow.context.now())
        except ParcelError as error:
            _give_up(error)
        self._record("parcel.custody_changed", cause_id)

    def confirm(self, event: CustodyEvent, decision: Decision, *, cause_id: UUID) -> None:
        before = self._parcel.version
        try:
            self._parcel.confirm_handover(ConfirmedPair(event, decision), self._uow.context.now())
        except ParcelError as error:
            raise ApplyFaultError(type(error).__name__) from error
        if self._parcel.version != before:
            self._record("parcel.handover_confirmed", cause_id)

    def _record(self, action: str, cause_id: UUID) -> None:
        self._saved.save(self._parcel)
        journal(self._uow).record(action, self._parcel, cause_id=cause_id)

    def _arrival(self, places: Places, event: CustodyEvent, at: datetime) -> Arrival | None:
        if not self._parcel.needs_arrival(event):
            return None
        location_id: str | None = event.to_holder.id
        if event.to_holder.kind == "COMPARTMENT":
            location_id = self._facts.sites(self._uow.session).location_of(event.to_holder.id)
        if location_id is None:
            raise MovementRefusedError("UnknownCompartment")
        return places.arrive(UUID(self._parcel.id), UUID(location_id), at)

    def _door(self, evidence: Evidence) -> DoorReport | None:
        door = evidence.door
        if door is None:
            return None
        sites = self._facts.sites(self._uow.session)
        location_id = sites.location_of(door.compartment_id)
        if location_id is None:
            raise MovementRefusedError("UnknownCompartment")
        return DoorReport(
            location_id=location_id,
            compartment_id=door.compartment_id,
            reserved_for_parcel=sites.is_reserved_for(door.compartment_id, self._parcel.id),
            opened=door.opened,
            closed=door.closed,
            item_inside=door.item_inside,
        )

    def _approval(self, event: CustodyEvent, evidence: Evidence) -> DualApproval | None:
        if event.kind != "TAKE_CUSTODY":
            return None
        approvers = self._facts.approvers(self._uow.session)
        if not approvers.are_staff(evidence.approver_ids, event.to_holder.id):
            raise MovementRefusedError("ApproversNotStaff")
        first, second = evidence.approver_ids[:2]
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
