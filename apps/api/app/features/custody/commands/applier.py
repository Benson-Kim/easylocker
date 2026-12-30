from collections.abc import Callable, Mapping
from contextlib import AbstractContextManager
from dataclasses import dataclass, replace
from datetime import datetime, timedelta
from types import MappingProxyType
from uuid import UUID

from app.features.custody.commands.intake import links_to
from app.features.custody.commands.movements import Movements
from app.features.custody.domain.chain import AccessRecord
from app.features.custody.domain.exception import (
    AFTER_THE_HOLD,
    BEFORE_THE_HOLD,
    CustodyException,
    ExceptionKind,
)
from app.features.custody.domain.log import Held, StoredEvent, from_ms, to_ms
from app.features.custody.domain.outcome import AppliedState, EventOutcome, ServerFlag
from app.features.custody.domain.payloads import (
    ATTEMPT_FAILED,
    HEARD_BY_THE_HOLDER,
    PAYMENT_CLAIMED,
    RECIPIENT_REFUSED,
    CustodyReport,
    Observation,
    read_payload,
)
from app.features.custody.ports import (
    ApplyFaultError,
    Chain,
    Corrections,
    CustodyRules,
    EventLog,
    Exceptions,
    Faults,
    HoldsOnParcels,
    LockedParcel,
    Outcomes,
    Parcels,
    RulesInForce,
    ToldVisit,
)
from app.features.devices.commands import Device, DeviceLogs
from app.shared.request_context import RequestContext
from easylocker_rules import (
    Decision,
    Holder,
    Receipt,
    effective_time_ms,
    judge_envelope,
    judge_event,
    rejudge_pending_event,
)
from easylocker_rules import Device as RuleDevice
from easylocker_rules.custody import TERMINAL_STATES

KnownDevices = Callable[[UUID], Device]
AS_CORRECTED: ServerFlag = "AS_CORRECTED"
OUT_OF_TURN = ("NOT_HOLDER", "AFTER_TERMINAL", "WRONG_STATE")
"""The code was right, and only the parcel was not where the device says."""
REFUSED = "REFUSED"
NOT_COUNTED: Mapping[str, ServerFlag] = MappingProxyType(
    {
        PAYMENT_CLAIMED: "CLAIM_NOT_COUNTED",
        ATTEMPT_FAILED: "VISIT_NOT_COUNTED",
        RECIPIENT_REFUSED: "REFUSAL_NOT_COUNTED",
    }
)


@dataclass(frozen=True)
class Tools:
    """What the applier works with. All of it joins one transaction."""

    devices: DeviceLogs
    known_devices: KnownDevices
    parcels: Parcels
    log: EventLog
    outcomes: Outcomes
    chain: Chain
    exceptions: Exceptions
    faults: Faults
    holds: HoldsOnParcels
    movements: Movements
    corrections: Corrections
    rules: RulesInForce
    savepoint: Callable[[], AbstractContextManager[object]]
    report_fault: Callable[[UUID, ApplyFaultError], None]


class Applier:
    """Judges stored events with the shared rule and carries out what it decides.

    Locks are always taken in this order: the device, its parcel, then grants. One transaction
    touches one device and one parcel, so no two of them can wait for each other.
    """

    def __init__(self, context: RequestContext, tools: Tools) -> None:
        self._context = context
        self._tools = tools

    def judge_next(self, device_id: UUID) -> bool:
        """Judges the device's next event, in its own transaction. False when none is waiting.

        Raises ApplyFaultError when the fault is ours. The event then stays received, and those
        behind it wait too, because a device's events apply strictly in order.
        """
        device = self._tools.devices.lock(device_id)
        number = device.log.judged_through + 1
        if number > device.log.acknowledged_through:
            return False
        stored = self._tools.log.at(device_id, number)
        if stored is None:
            raise ApplyFaultError(f"event {number} is acknowledged and not held")
        effective_at = self._judge(device, stored)
        device.judged(number, effective_at)
        self._tools.devices.save(device)
        return True

    def recheck(self, parcel_id: UUID) -> int:
        """Judges a parcel's waiting events again, for the jobs that close the window."""
        self._tools.outcomes.lock_parcel(parcel_id)
        parcel = self._tools.parcels.lock(parcel_id)
        return self._recheck(parcel_id, parcel, self._tools.rules.at(self._context.now()))

    def _judge(self, device: Device, stored: StoredEvent) -> datetime | None:
        now, rules = self._context.now(), self._tools.rules.at(self._context.now())
        previous = device.log.effective_at
        waiting = replace(
            self._tools.outcomes.of(stored.id),
            previous_effective_at=previous,
            effective_at=previous,
        )
        event = stored.entry.event
        payload = read_payload(event.kind, event.payload, event.occurred_at_ms) if event else None
        if event is None or payload is None:
            self._finish(device, stored, waiting, Decision("QUARANTINED", "MALFORMED"), None, now)
            return previous
        before = self._tools.log.at(stored.device_id, stored.sequence - 1)
        receipt = self._receipt(device, stored, before, previous)
        waiting = replace(
            waiting, own_flags=self._own_flags(stored, payload, rules, has_previous=bool(before))
        )
        after_ms = effective_time_ms(event.occurred_at_ms, receipt, rules.rule.clock_skew_ms)
        effective_at = from_ms(after_ms) if after_ms is not None else None
        if isinstance(payload, Observation):
            decision = judge_envelope(receipt, _standing(stored)) or Decision("APPLY")
            if decision.outcome != "QUARANTINED":
                waiting = replace(waiting, effective_at=effective_at)
            if decision.outcome == "APPLY" and payload.kind in HEARD_BY_THE_HOLDER:
                self._hear(device, stored, payload, waiting)
                return waiting.effective_at
            self._finish(device, stored, waiting, decision, None, now)
            if decision.outcome == "APPLY":
                self._observe(device, stored, payload, effective_at or stored.received_at)
            return waiting.effective_at
        return self._judge_custody(device, stored, payload, receipt, waiting, effective_at, rules)

    def _judge_custody(
        self,
        device: Device,
        stored: StoredEvent,
        report: CustodyReport,
        receipt: Receipt,
        waiting: EventOutcome,
        effective_at: datetime | None,
        rules: CustodyRules,
    ) -> datetime | None:
        parcel_id = UUID(report.event.parcel_id)
        self._tools.outcomes.lock_parcel(parcel_id)
        parcel = self._tools.parcels.lock(parcel_id)
        context = self._tools.movements.context(device, stored, report, parcel, rules.rule)
        decision = judge_event(report.event, receipt, context)
        if decision.outcome != "QUARANTINED":
            waiting = replace(
                waiting,
                effective_at=effective_at,
                parcel_id=parcel_id,
                handover_id=UUID(report.event.handover_id),
            )
        applied = self._carry_out(device, stored, report, waiting, decision, parcel)
        if applied:
            self._recheck(parcel_id, parcel, rules)
        return waiting.effective_at

    def _carry_out(
        self,
        device: Device,
        stored: StoredEvent,
        report: CustodyReport,
        waiting: EventOutcome,
        decision: Decision,
        parcel: LockedParcel | None,
    ) -> bool:
        """Whether the parcel moved."""
        now = self._context.now()
        held_since = self._held_since(report)
        decision, detail = self._beside_a_correction(report, waiting, decision)
        if decision.outcome == "DUPLICATE" and detail:
            waiting = replace(waiting, own_flags=(*waiting.own_flags, AS_CORRECTED))
        after_cancel = (
            parcel is not None
            and decision.reason == "AFTER_TERMINAL"
            and parcel.collected_after_cancel(decision.movement)
        )
        if after_cancel:
            decision = replace(decision, outcome="APPLY", reason=None)
            waiting = replace(waiting, own_flags=(*waiting.own_flags, "AFTER_CANCEL"))
        if decision.outcome == "APPLY":
            if parcel is None or waiting.effective_at is None:
                raise ApplyFaultError("an applied event has a parcel and a usable time")
            refusal = self._tools.movements.apply(
                parcel, device, stored, report, decision, waiting.effective_at, now
            )
            if refusal is not None:
                decision, detail = refusal.decision, refusal.why
        elif "CONFIRMS_PAIR" in decision.flags and parcel is not None:
            self._tools.movements.confirm(parcel, report, decision, stored.id, now)
        self._finish(
            device, stored, waiting, decision, detail, now, parcel_known=parcel is not None
        )
        applied = decision.outcome == "APPLY"
        if applied and after_cancel:
            self._give_to_support(ExceptionKind.COLLECTED_AFTER_CANCEL, stored, waiting, now)
        elif applied and held_since is not None:
            was_after = waiting.effective_at and waiting.effective_at >= held_since
            detail = AFTER_THE_HOLD if was_after else BEFORE_THE_HOLD
            kind = ExceptionKind.RELEASED_ON_HOLD
            self._give_to_support(kind, stored, waiting, now, detail=detail)
        elif applied and decision.movement == "PUT_BACK":
            self._give_to_support(ExceptionKind.PUT_BACK, stored, waiting, now)
        elif applied and self._left_a_faulty_place(report, waiting):
            self._give_to_support(ExceptionKind.RELEASED_IN_FAULT, stored, waiting, now)
        return applied

    def _held_since(self, report: CustodyReport) -> datetime | None:
        """Only of what leaves us. A phone that was offline did not know of the hold, so what it
        reports stands, and somebody goes after the goods. Another place may take them in."""
        event = report.event
        if event.to_holder.kind not in ("RECIPIENT", "SELLER"):
            return None
        return self._tools.holds.since(UUID(event.parcel_id), event.from_holder)

    def _beside_a_correction(
        self, report: CustodyReport, waiting: EventOutcome, decision: Decision
    ) -> tuple[Decision, str | None]:
        """Two people may have written down what this device says only now. When it says the same,
        nobody has to look. When it does not, the task says in what."""
        late = decision.outcome == "PENDING" or decision.reason in OUT_OF_TURN
        if not late or waiting.effective_at is None:
            return decision, None
        made = self._tools.corrections.last_made(UUID(report.event.parcel_id))
        if made is None or made.applied_at is None or waiting.effective_at > made.applied_at:
            return decision, None
        if made.agrees_with(report.event):
            return replace(decision, outcome="DUPLICATE", reason=None), AS_CORRECTED
        same_giver = report.event.from_holder == made.from_holder
        return decision, "CORRECTED_TO_ANOTHER" if same_giver else "CORRECTED_FROM_ANOTHER"

    def _left_a_faulty_place(self, report: CustodyReport, waiting: EventOutcome) -> bool:
        """The record says where the parcel is, so it stands. The place should have given nothing
        out, so somebody makes sure that the right person has it. Taking parcels to another place
        is what is meant to happen then."""
        giver, taker, moment = (
            report.event.from_holder,
            report.event.to_holder,
            waiting.effective_at,
        )
        if taker.kind not in ("RECIPIENT", "SELLER") or moment is None:
            return False
        return self._tools.faults.was_in_fault(giver, moment)

    def _give_to_support(
        self,
        kind: ExceptionKind,
        stored: StoredEvent,
        waiting: EventOutcome,
        now: datetime,
        *,
        detail: str | None = None,
    ) -> None:
        """The movement stands. Somebody has to decide what becomes of the goods, by a day."""
        self._tools.exceptions.add(
            CustodyException.open(
                kind,
                now,
                parcel_id=waiting.parcel_id,
                device_id=stored.device_id,
                device_event_ids=(stored.id,),
                detail=detail,
                due_at=now + self._tools.rules.at(now).decide_within,
            )
        )

    def _finish(
        self,
        device: Device,
        stored: StoredEvent,
        waiting: EventOutcome,
        decision: Decision,
        detail: str | None,
        now: datetime,
        *,
        parcel_known: bool = True,
    ) -> None:
        outcome = waiting.decided(decision, now, parcel_known=parcel_known)
        self._tools.outcomes.save(outcome)
        if "FLAG_DEVICE" in decision.flags and decision.reason:
            device.flag(decision.reason, now)
        kind = _exception_kind(outcome)
        if kind is not None:
            self._tools.exceptions.add(
                CustodyException.open(
                    kind,
                    now,
                    parcel_id=outcome.parcel_id,
                    device_id=stored.device_id,
                    device_event_ids=(stored.id,),
                    detail=detail or decision.reason,
                )
            )

    def _recheck(self, parcel_id: UUID, parcel: LockedParcel | None, rules: CustodyRules) -> int:
        """In the order the server received them, from the start again after each one that moves
        the parcel, until none changes. Those that waited in vain and that nobody decided about
        have their turn too: the hand-off they waited for may be the one that just came. A fault
        of ours leaves that one waiting and stops nothing else."""
        settled = 0
        moved = True
        while moved:
            moved = False
            for stored, outcome in (
                *self._tools.outcomes.waiting(parcel_id),
                *self._tools.outcomes.waited_in_vain(parcel_id),
            ):
                try:
                    with self._tools.savepoint():
                        after = self._rejudge(stored, outcome, parcel, rules)
                except ApplyFaultError as fault:
                    self._tools.report_fault(stored.id, fault)
                    parcel = self._tools.parcels.lock(parcel_id)
                    continue
                settled += after is not None
                if after:
                    moved = True
                    break
        return settled

    def _rejudge(
        self,
        stored: StoredEvent,
        outcome: EventOutcome,
        parcel: LockedParcel | None,
        rules: CustodyRules,
    ) -> bool | None:
        """None while it still waits, otherwise whether it moved the parcel."""
        event = stored.entry.event
        report = read_payload(event.kind, event.payload, event.occurred_at_ms) if event else None
        device = self._tools.known_devices(stored.device_id)
        if isinstance(report, Observation) and report.kind in HEARD_BY_THE_HOLDER:
            window = timedelta(milliseconds=rules.rule.pending_window_ms)
            is_over = self._context.now() >= stored.received_at + window
            settled = self._settle_heard(device, stored, report, outcome, parcel, is_over=is_over)
            return False if settled else None
        if not isinstance(report, CustodyReport):
            raise ApplyFaultError("only hand-offs, claims and visits wait")
        previous = outcome.previous_effective_at
        receipt = Receipt(
            sequence=stored.sequence,
            signature_valid=True,
            prev_hash_matches=True,
            sequence_status="NEW",
            received_at_ms=to_ms(stored.received_at),
            previous_effective_at_ms=to_ms(previous) if previous else None,
        )
        context = self._tools.movements.context(device, stored, report, parcel, rules.rule)
        now = self._context.now()
        decision = rejudge_pending_event(report.event, receipt, context, to_ms(now))
        if outcome.state is AppliedState.CONFLICT:
            decision, _ = self._beside_a_correction(report, outcome, decision)
            if decision.outcome not in ("APPLY", "DUPLICATE"):
                return None
            self._tools.movements.settle_open(stored.id, now)
            return self._carry_out(device, stored, report, outcome.reopened(), decision, parcel)
        if decision.outcome == "PENDING":
            self._tools.outcomes.save(
                outcome.decided(decision, now, parcel_known=parcel is not None)
            )
            return None
        return self._carry_out(device, stored, report, outcome, decision, parcel)

    def _receipt(
        self,
        device: Device,
        stored: StoredEvent,
        before: StoredEvent | None,
        previous: datetime | None,
    ) -> Receipt:
        event = stored.entry.event
        if event is None:
            raise AssertionError("an unreadable entry has no receipt")
        held = Held(
            0,
            {before.sequence: before.entry.event_hash} if before else {},
            {before.sequence} if before and before.entry.event is None else set(),
            (),
        )
        return Receipt(
            sequence=stored.sequence,
            signature_valid=event.device_id == str(device.id)
            and event.is_signed_by(device.key.public),
            prev_hash_matches=links_to(event.prev_hash, stored.sequence, held),
            sequence_status="NEW",
            received_at_ms=to_ms(stored.received_at),
            previous_effective_at_ms=to_ms(previous) if previous else None,
        )

    @staticmethod
    def _own_flags(
        stored: StoredEvent,
        payload: CustodyReport | Observation,
        rules: CustodyRules,
        *,
        has_previous: bool,
    ) -> tuple[ServerFlag, ...]:
        flags: list[ServerFlag] = []
        if stored.sequence > 1 and not has_previous:
            flags.append("AFTER_GAP")
        stated = payload.stated_at_ms if isinstance(payload, CustodyReport) else None
        if stated is not None:
            age_ms = to_ms(stored.received_at) - stated
            if not 0 <= age_ms <= rules.paper_max_age.total_seconds() * 1000:
                flags.append("STATED_TIME_SUSPECT")
        return tuple(flags)

    def _hear(
        self, device: Device, stored: StoredEvent, heard: Observation, waiting: EventOutcome
    ) -> None:
        parcel_id = UUID(heard.fields["parcel_id"])
        self._tools.outcomes.lock_parcel(parcel_id)
        parcel = self._tools.parcels.lock(parcel_id)
        waiting = replace(waiting, parcel_id=parcel_id)
        self._settle_heard(device, stored, heard, waiting, parcel, is_over=False)

    def _settle_heard(
        self,
        device: Device,
        stored: StoredEvent,
        heard: Observation,
        waiting: EventOutcome,
        parcel: LockedParcel | None,
        *,
        is_over: bool,
    ) -> bool:
        """Only what was said to the holder of the parcel counts, and only visits of riders who
        have it or had it: a phone without network tells of its visit after the shop has told that
        it took the parcel in. Either can arrive before the hand-off that made this device the
        holder, so it waits for that as a hand-off would. When it waited in vain nobody has to look
        at it: the seller can answer without a claim, and a rider who never had the parcel visited
        nobody and offered it to nobody."""
        parcel_id = UUID(heard.fields["parcel_id"])
        is_claim = heard.kind == PAYMENT_CLAIMED
        in_vain = NOT_COUNTED[heard.kind]
        ended = parcel is not None and parcel.for_rule().state in TERMINAL_STATES
        is_visit = heard.kind in (ATTEMPT_FAILED, RECIPIENT_REFUSED)
        counts = parcel is not None and not ended and _speaks_for(device, parcel.holder)
        counts = counts or (is_visit and self._rode_with_it(device, parcel_id))
        decision = Decision("APPLY")
        at = waiting.effective_at or stored.received_at
        if parcel is not None and counts and is_claim:
            parcel.payment_claimed(stored.id, at)
        elif parcel is not None and counts:
            if not self._heard_at_the_door(device, stored, heard, at, parcel):
                waiting = replace(waiting, own_flags=(*waiting.own_flags, in_vain))
        elif ended or is_over:
            waiting = replace(waiting, own_flags=(*waiting.own_flags, in_vain))
        else:
            decision = Decision("PENDING")
        self._tools.outcomes.save(
            waiting.decided(decision, self._context.now(), parcel_known=parcel is not None)
        )
        return decision.outcome != "PENDING"

    def _heard_at_the_door(
        self,
        device: Device,
        stored: StoredEvent,
        heard: Observation,
        at: datetime,
        parcel: LockedParcel,
    ) -> bool:
        """Whether it counts. An earlier app writes a refusal down as a failed visit."""
        reason = heard.fields["reason"]
        visit = self._told_visit(device, stored, heard, at, parcel)
        if heard.kind == ATTEMPT_FAILED and reason != REFUSED:
            return parcel.visit_failed(visit)
        said = "NOT_SAID" if heard.kind == ATTEMPT_FAILED else reason
        by_rider = device.owner.user_id is not None
        refused = parcel.refused(
            said, stored.id, replace(visit, reason=REFUSED) if by_rider else None
        )
        if refused.in_doubt:
            now = self._context.now()
            self._tools.exceptions.add(
                CustodyException.open(
                    ExceptionKind.REFUSAL_IN_DOUBT,
                    now,
                    parcel_id=UUID(heard.fields["parcel_id"]),
                    device_id=device.id,
                    device_event_ids=(stored.id,),
                    detail="NOT_SHOWN",
                    due_at=now + self._tools.rules.at(now).decide_within,
                )
            )
        return refused.counts

    def _rode_with_it(self, device: Device, parcel_id: UUID) -> bool:
        rider = device.owner.user_id
        return rider is not None and self._tools.chain.has_ridden(parcel_id, rider)

    def _told_visit(
        self,
        device: Device,
        stored: StoredEvent,
        heard: Observation,
        at: datetime,
        parcel: LockedParcel,
    ) -> ToldVisit:
        owner, handed_on_at = device.owner, None
        if owner.user_id is not None and not _speaks_for(device, parcel.holder):
            parcel_id = UUID(heard.fields["parcel_id"])
            handed_on_at = self._tools.chain.handed_on_at(parcel_id, owner.user_id)
        skew = timedelta(milliseconds=self._tools.rules.at(self._context.now()).rule.clock_skew_ms)
        return ToldVisit(
            stored.id,
            owner.user_id,
            owner.organisation_id,
            heard.fields["reason"],
            at,
            heard.fields.get("visit"),
            stored.entry.position,
            after_hand_on=handed_on_at is not None and at > handed_on_at + skew,
        )

    def _observe(
        self, device: Device, stored: StoredEvent, seen: Observation, effective_at: datetime
    ) -> None:
        fields = seen.fields
        if seen.kind == "HEARTBEAT":
            device.report_battery(fields["battery_pct"])
        elif seen.kind in ("CODE_REJECTED", "TAMPER"):
            self._tools.chain.log_access(_refused_access(device, stored, seen, effective_at))
            if fields["reason"] == "WRONG_CODE" and fields["grant_id"]:
                self._tools.movements.wrong_code(device, stored, UUID(fields["grant_id"]))
        elif seen.kind == "CONTENTS_UNKNOWN":
            self._tools.exceptions.add(
                CustodyException.open(
                    ExceptionKind.CONTENTS_UNKNOWN,
                    self._context.now(),
                    parcel_id=UUID(fields["parcel_id"]),
                    device_id=device.id,
                    device_event_ids=(stored.id,),
                    detail=fields["reason"],
                )
            )


def _speaks_for(device: Device, holder: Holder) -> bool:
    owner = device.owner
    rider, place = holder.kind == "RIDER", holder.kind == "LOCATION"
    return (rider and holder.id == str(owner.user_id)) or (
        place and holder.id == str(owner.location_id)
    )


def _refused_access(
    device: Device, stored: StoredEvent, seen: Observation, effective_at: datetime
) -> AccessRecord:
    fields: Mapping[str, str | None] = seen.fields
    grant, compartment = fields.get("grant_id"), fields.get("compartment_id")
    return AccessRecord(
        actor_kind="grant" if grant else "device",
        actor_id=UUID(grant) if grant else device.id,
        action="tamper" if seen.kind == "TAMPER" else "code_rejected",
        outcome="refused" if seen.kind == "CODE_REJECTED" else "alarm",
        device_event_id=stored.id,
        occurred_at=effective_at,
        location_id=device.owner.location_id,
        compartment_id=UUID(compartment) if compartment else None,
        reason=fields["reason"],
    )


def _standing(stored: StoredEvent) -> RuleDevice:
    return RuleDevice(str(stored.device_id), stored.status_at_receipt, stored.revoked_at_sequence)


def _exception_kind(outcome: EventOutcome) -> ExceptionKind | None:
    """A refused observation, such as a heartbeat from a revoked phone, moves no parcel and needs
    nobody."""
    if outcome.state is AppliedState.QUARANTINED:
        return ExceptionKind.QUARANTINED
    if outcome.state is AppliedState.CONFLICT and outcome.parcel_id and outcome.reason:
        return ExceptionKind(outcome.reason.lower())
    return None
