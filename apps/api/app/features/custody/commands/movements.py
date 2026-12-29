from collections.abc import Callable
from contextlib import AbstractContextManager
from dataclasses import dataclass, replace
from datetime import datetime
from uuid import UUID

from app.features.custody.domain.chain import AccessRecord, ChainLink
from app.features.custody.domain.log import StoredEvent
from app.features.custody.domain.outcome import EventOutcome
from app.features.custody.domain.payloads import CustodyReport
from app.features.custody.events import TAKEN_BY_ANOTHER
from app.features.custody.ports import (
    Chain,
    Compartments,
    DoorEvidence,
    EventLog,
    Evidence,
    Exceptions,
    Grants,
    LockedParcel,
    MovementRefusedError,
    Outcomes,
    PaperCodes,
)
from app.features.devices.commands import Device, DeviceKind
from app.shared.ports import Outbox, Subject
from easylocker_rules import CustodyContext, CustodySettings, Decision
from easylocker_rules import Device as RuleDevice

_ACCESS = {
    "COLLECT": "collect",
    "DEPOSIT": "deposit",
    "HANDOVER": "handover",
    "RETURN": "return",
    "RETURN_HANDOVER": "return",
}


@dataclass(frozen=True)
class Refusal:
    """The rule accepted the event and the parcel did not. `why` names the parcel's rule."""

    decision: Decision
    why: str


class Movements:
    """What judging, applying, and accepting by hand have in common."""

    def __init__(
        self,
        log: EventLog,
        outcomes: Outcomes,
        chain: Chain,
        grants: Grants,
        papers: PaperCodes,
        compartments: Compartments,
        exceptions: Exceptions,
        savepoint: Callable[[], AbstractContextManager[object]],
        outbox: Outbox,
    ) -> None:
        self._log = log
        self._outcomes = outcomes
        self._chain = chain
        self._grants = grants
        self._papers = papers
        self._compartments = compartments
        self._exceptions = exceptions
        self._savepoint = savepoint
        self._outbox = outbox

    def context(
        self,
        device: Device,
        stored: StoredEvent,
        report: CustodyReport,
        parcel: LockedParcel | None,
        settings: CustodySettings,
    ) -> CustodyContext:
        event = report.event
        handover, parcel_id = UUID(event.handover_id), UUID(event.parcel_id)
        code = report.paper_code
        return CustodyContext(
            device=self._speaker(device, stored, report),
            parcel=parcel.for_rule() if parcel else None,
            leg_kind=parcel.leg_kind(event.leg_id) if parcel else None,
            grant=self._grants.for_event(UUID(event.grant_id), device.id, handover)
            if parcel and event.grant_id
            else None,
            paper_code_valid=code is not None
            and parcel is not None
            and self._papers.is_printed(code, handover, parcel_id),
            applied_handover=self._outcomes.applied_handover(handover, parcel_id),
            settings=settings,
        )

    def _speaker(self, device: Device, stored: StoredEvent, report: CustodyReport) -> RuleDevice:
        """A controller speaks for its compartments only, never for the place around them."""
        owner, controls = device.owner, device.kind is DeviceKind.LOCKER_CONTROLLER
        operators = [
            holder.id
            for holder in (report.event.from_holder, report.event.to_holder)
            if holder.kind == "OPERATOR"
        ]
        return RuleDevice(
            id=str(device.id),
            status_at_receipt=stored.status_at_receipt,
            revoked_at_sequence=stored.revoked_at_sequence,
            rider_id=str(owner.user_id) if owner.user_id else None,
            location_id=str(owner.location_id) if owner.location_id and not controls else None,
            compartment_ids=self._compartments.of_controller(owner.location_id)
            if owner.location_id and controls
            else frozenset(),
            is_operations=device.kind is DeviceKind.OPERATIONS
            and all(operator == str(owner.organisation_id) for operator in operators),
        )

    def apply(
        self,
        parcel: LockedParcel,
        device: Device,
        stored: StoredEvent,
        report: CustodyReport,
        decision: Decision,
        effective_at: datetime,
        now: datetime,
    ) -> Refusal | None:
        """Moves the parcel, spends the grant and writes the chain, or does none of it."""
        link = ChainLink.applied(stored, report, effective_at, now)
        event = report.event

        def also() -> None:
            if event.grant_id:
                handover = UUID(event.handover_id)
                self._grants.consume(UUID(event.grant_id), device.id, handover, effective_at)
            self._log_access(device, stored, report, decision, effective_at)
            taken_by = report.taken_by
            if taken_by is not None and taken_by.who != "RECIPIENT":
                said = {"at": effective_at.isoformat(), "named_since_ms": taken_by.named_since_ms}
                self._outbox.enqueue(
                    TAKEN_BY_ANOTHER, said, subject=Subject("parcel", link.parcel_id)
                )

        return self._move(parcel, device, stored, report, decision, effective_at, link, now, also)

    def accept(
        self,
        parcel: LockedParcel,
        device: Device,
        stored: StoredEvent,
        report: CustodyReport,
        decision: Decision,
        occurred_at: datetime,
        person: UUID,
        now: datetime,
    ) -> Refusal | None:
        """A person accepts a refused event. The chain gets their correction, and no grant is
        spent, because the grant did not carry this movement."""
        event = report.event
        link = ChainLink.corrective(
            UUID(event.parcel_id),
            event.from_holder,
            event.to_holder,
            (stored.id,),
            person,
            now,
            handover_id=UUID(event.handover_id),
            occurred_at=occurred_at,
        )
        return self._move(parcel, device, stored, report, decision, occurred_at, link, now, None)

    def _move(
        self,
        parcel: LockedParcel,
        device: Device,
        stored: StoredEvent,
        report: CustodyReport,
        decision: Decision,
        effective_at: datetime,
        link: ChainLink,
        now: datetime,
        also: Callable[[], None] | None,
    ) -> Refusal | None:
        try:
            with self._savepoint():
                confirmed = parcel.apply(
                    report.event,
                    decision,
                    device_id=device.id,
                    effective_at=effective_at,
                    evidence=replace(
                        self._evidence(device.id, stored, report),
                        decided_by_person=link.resolver_id is not None,
                    ),
                    cause_id=stored.id,
                )
                self._chain.add(link)
                for handover_id in confirmed:
                    self._confirm_earlier(handover_id, UUID(report.event.parcel_id), now)
                if also is not None:
                    also()
        except MovementRefusedError as refused:
            conflict = replace(decision, outcome="CONFLICT", reason="WRONG_STATE", flags=())
            return Refusal(conflict, refused.refusal)
        return None

    def _confirm_earlier(self, handover_id: UUID, parcel_id: UUID, now: datetime) -> None:
        first = self._outcomes.applied_event(handover_id, parcel_id)
        if first is None:
            return
        self._outcomes.save(first.confirmed(now))
        self.settle_open(first.event_id, now)

    def settle_open(self, event_id: UUID, now: datetime) -> None:
        """Nobody has to look at it any more."""
        found = self._exceptions.lock_open(event_id)
        if found is not None:
            before = found.version
            found.settle_itself(now)
            self._exceptions.save(found, before)

    def confirm(
        self,
        parcel: LockedParcel,
        report: CustodyReport,
        decision: Decision,
        cause_id: UUID,
        now: datetime,
    ) -> None:
        event = report.event
        first: EventOutcome | None = self._outcomes.applied_event(
            UUID(event.handover_id), UUID(event.parcel_id)
        )
        if first is None:
            raise AssertionError("a pair has a first half")
        if first.awaiting_confirmation:
            parcel.confirm(event, decision, cause_id=cause_id)
        self._outcomes.save(first.confirmed(now))
        self.settle_open(first.event_id, now)

    def wrong_code(self, device: Device, stored: StoredEvent, grant_id: UUID) -> None:
        self._grants.reject(grant_id, device.id, stored.sequence, device.owner.location_id)

    def _evidence(self, device_id: UUID, stored: StoredEvent, report: CustodyReport) -> Evidence:
        return Evidence(
            self._door(device_id, stored, report),
            report.approval_id,
            report.approver_ids,
            report.reason,
        )

    def _door(
        self, device_id: UUID, stored: StoredEvent, report: CustodyReport
    ) -> DoorEvidence | None:
        """From the controller's own earlier events. Without numbers the power was out, and only
        an occupied compartment proves the deposit."""
        compartment = report.event.to_holder
        if compartment.kind != "COMPARTMENT":
            return None
        proof = report.door
        if proof is None:
            return DoorEvidence(compartment.id, True, report.item_inside, report.item_inside)
        numbers = {n for n in (proof.opened_sequence, proof.closed_sequence) if n is not None}
        if not numbers:
            seen = proof.occupied is True
            return DoorEvidence(compartment.id, seen, seen, proof.occupied)
        found = self._log.door_events(
            device_id, [number for number in numbers if number < stored.sequence]
        )
        in_order = (proof.opened_sequence or 0) < (proof.closed_sequence or 0)
        seen = proof.occupied is True

        def happened(number: int | None, kind: str) -> bool:
            return seen if number is None else found.get(number) == (kind, compartment.id)

        return DoorEvidence(
            compartment.id,
            happened(proof.opened_sequence, "DOOR_OPENED"),
            happened(proof.closed_sequence, "DOOR_CLOSED")
            and (in_order or proof.closed_sequence is None),
            proof.occupied,
        )

    def _log_access(
        self,
        device: Device,
        stored: StoredEvent,
        report: CustodyReport,
        decision: Decision,
        effective_at: datetime,
    ) -> None:
        action = _ACCESS.get(decision.movement or "")
        if action is None or device.owner.location_id is None:
            return
        event = report.event
        ends = (event.from_holder, event.to_holder)
        compartment = next((end.id for end in ends if end.kind == "COMPARTMENT"), None)
        self._chain.log_access(
            AccessRecord(
                actor_kind="grant" if event.grant_id else "device",
                actor_id=UUID(event.grant_id) if event.grant_id else device.id,
                action=action,  # type: ignore[arg-type]
                outcome="done",
                device_event_id=stored.id,
                occurred_at=effective_at,
                location_id=device.owner.location_id,
                compartment_id=UUID(compartment) if compartment else None,
                parcel_id=UUID(event.parcel_id),
            )
        )
