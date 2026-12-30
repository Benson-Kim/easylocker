"""A small in-memory server that applies the custody document to whatever devices send.

It exists to check the outcomes that scenarios declare. Every judgement comes from the shared
rule; only the storage, ordering and parcel bookkeeping around it live here.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field, replace
from types import MappingProxyType
from typing import Literal

from device_sim.clock import DAY_MS, HOUR_MS, MINUTE_MS, Clock
from device_sim.encoding import LARGEST_INTEGER
from device_sim.errors import BatchRefusedError, PublishedKeyError, UnreadableMessageError
from device_sim.payloads import CUSTODY_PAYLOADS, Manual, Movement, parse_payload
from device_sim.requests import SyncRequest
from device_sim.signing import PUBLISHED_TEST_KEY_IDS, PublicKey
from device_sim.wire import GENESIS_HASH, BatchAck, DeviceEvent, DeviceStanding
from easylocker_rules import (
    AppliedHandover,
    CustodyContext,
    CustodyEvent,
    CustodySettings,
    Decision,
    Delivery,
    Device,
    Grant,
    Holder,
    Parcel,
    Receipt,
    effective_time_ms,
    judge_envelope,
    judge_event,
    rejudge_pending_event,
)
from easylocker_rules.custody import (
    EventKind,
    Flag,
    LegKind,
    MovementKind,
    Outcome,
    ParcelState,
    Reason,
)

DEFAULT_SETTINGS = CustodySettings(
    clock_skew_ms=10 * MINUTE_MS,
    dispute_window_ms=30 * MINUTE_MS,
    pending_window_ms=48 * HOUR_MS,
)

_STATE_AFTER: Mapping[MovementKind, ParcelState] = MappingProxyType(
    {
        "COLLECT": "IN_TRANSIT",
        "DEPOSIT": "IN_LOCKER",
        "HANDOVER": "DELIVERED",
        "PUT_BACK": "DISPUTED",
        "RETURN": "RETURNING",
        "RETURN_HANDOVER": "RETURNED",
        "TAKE_CUSTODY": "IN_CUSTODY",
    }
)


GAP_ALERT_MS = 24 * HOUR_MS
PAPER_MAX_AGE_MS = 7 * DAY_MS

ServerReason = Reason | Literal["GAP_CLOSED"]
ServerFlag = Flag | Literal["AFTER_GAP", "STATED_TIME_SUSPECT"]


@dataclass(frozen=True)
class Verdict:
    """`RECEIVED` means stored but not judged, because an earlier number is missing.

    `GAP_CLOSED`, `AFTER_GAP` and `STATED_TIME_SUSPECT` come from the server around the rule.
    """

    outcome: Outcome | Literal["RECEIVED"]
    reason: ServerReason | None = None
    flags: tuple[ServerFlag, ...] = ()

    def flagged(self, *flags: ServerFlag) -> "Verdict":
        return replace(self, flags=(*flags, *self.flags))

    @classmethod
    def of(cls, decision: Decision) -> "Verdict":
        return cls(decision.outcome, decision.reason, decision.flags)


RECEIVED = Verdict("RECEIVED")


@dataclass
class ParcelRecord:
    parcel_id: str
    parcel: Parcel
    destination: Holder | None
    legs: Mapping[str, LegKind]
    paper_codes: Mapping[str, str] = field(default_factory=dict)

    def take(self, event: CustodyEvent, movement: MovementKind, device_id: str) -> None:
        """Take the new holder and state from an applied movement."""
        delivery = (
            Delivery(device_id, event.from_holder, event.occurred_at_ms)
            if movement == "HANDOVER"
            else None
        )
        self.parcel = Parcel(self._state_after(event, movement), event.to_holder, False, delivery)

    def _state_after(self, event: CustodyEvent, movement: MovementKind) -> ParcelState:
        if movement != "TRANSFER":
            return _STATE_AFTER[movement]
        if event.to_holder.kind != "LOCATION":
            return "IN_TRANSIT"
        return "AT_POINT" if event.to_holder == self.destination else "AT_HUB"


def _read(event: DeviceEvent) -> DeviceEvent | None:
    try:
        return DeviceEvent.read(event.to_wire())
    except UnreadableMessageError:
        return None


@dataclass
class _Stored:
    """`readable` is False when the entry is kept as it came but is not an event at all."""

    event: DeviceEvent
    readable: bool
    received_at_ms: int
    device: Device
    verdict: Verdict = RECEIVED
    receipt: Receipt | None = None
    custody: CustodyEvent | None = None
    paper: Manual | None = None
    confirmed: bool = False


@dataclass(frozen=True)
class GapDecision:
    """A person's decision that these numbers will never come."""

    device_id: str
    missing: tuple[int, ...]
    reason: str
    decided_by: str


@dataclass
class _Registration:
    device: Device
    public_key: PublicKey
    stored: dict[int, _Stored] = field(default_factory=dict)
    closed: set[int] = field(default_factory=set)
    judged_through: int = 0
    effective_at_ms: int | None = None

    def hash_before(self, sequence: int) -> str | None:
        """None when there is nothing to compare with: no event there, or an unreadable one."""
        if sequence == 1:
            return GENESIS_HASH
        previous = self.stored.get(sequence - 1)
        return previous.event.hash if previous and previous.readable else None

    def accepts(self, event: DeviceEvent) -> bool:
        return event.device_id == self.device.id and event.is_signed_by(self.public_key)

    def numbers(self, events: Sequence[DeviceEvent]) -> list[int | None]:
        """The number each entry takes in this device's log.

        An entry without a number of this device's own fills the hole that the device's own
        numbering leaves for it, so it cannot hold up the events behind it. Without a hole it
        takes none: a number given to it could be the device's next honest one.
        """
        numbers = [
            event.sequence if self._claims_a_number(event) else self._number_kept_for(event)
            for event in events
        ]
        below = self.judged_through
        for place, number in enumerate(numbers):
            if number is None:
                behind = [n for n in (*numbers[place + 1 :], *self.stored) if n and n > below]
                if behind and min(behind) > below + 1:
                    number = numbers[place] = below + 1
            below = number or below
        return numbers

    def _claims_a_number(self, event: DeviceEvent) -> bool:
        return (
            event.device_id == self.device.id
            and type(event.sequence) is int
            and 1 <= event.sequence <= LARGEST_INTEGER
        )

    def _number_kept_for(self, event: DeviceEvent) -> int | None:
        return next(
            (number for number, kept in self.stored.items() if kept.event.hash == event.hash), None
        )


@dataclass(frozen=True)
class Arrival:
    """One event as it came in one batch, and what the server thought of it then."""

    batch_number: int
    event: DeviceEvent
    verdict: Verdict


class ReferenceServer:
    def __init__(
        self,
        clock: Clock,
        settings: CustodySettings = DEFAULT_SETTINGS,
        *,
        test_mode: bool = False,
    ) -> None:
        self._test_mode = test_mode
        self._clock = clock
        self._settings = settings
        self._devices: dict[str, _Registration] = {}
        self._parcels: dict[str, ParcelRecord] = {}
        self._grants: dict[str, Grant] = {}
        self._handovers: dict[tuple[str, str], AppliedHandover] = {}
        self._applied: dict[tuple[str, str], _Stored] = {}
        self.gap_decisions: list[GapDecision] = []
        self._pending: list[_Stored] = []
        self._batch_count = 0
        self.arrivals: list[Arrival] = []

    def register_device(self, device: Device, public_key: PublicKey) -> None:
        if public_key.key_id in PUBLISHED_TEST_KEY_IDS and not self._test_mode:
            raise PublishedKeyError("a key from the shared vectors cannot be paired")
        self._devices[device.id] = _Registration(device, public_key)

    def register_parcel(self, record: ParcelRecord) -> None:
        self._parcels[record.parcel_id] = record

    def register_grant(self, grant: Grant) -> None:
        self._grants[grant.id] = grant

    def revoke_grant(self, grant_id: str) -> None:
        self._grants[grant_id] = replace(self._grants[grant_id], revoked=True)

    def set_device_status(self, device_id: str, status: DeviceStanding) -> int | None:
        """Returns the revocation point: the last sequence seen when the device was revoked."""
        registration = self._devices[device_id]
        point = max(registration.stored, default=0) if status == "REVOKED" else None
        registration.device = replace(
            registration.device, status_at_receipt=status, revoked_at_sequence=point
        )
        return point

    def parcel(self, parcel_id: str) -> Parcel:
        return self._parcels[parcel_id].parcel

    def final_verdict(self, event: DeviceEvent) -> Verdict | None:
        """None when this exact event never arrived."""
        stored = self._find(event)
        if stored is not None:
            return stored.verdict
        seen = [arrival.verdict for arrival in self.arrivals if arrival.event.hash == event.hash]
        return seen[-1] if seen else None

    def held_hash(self, device_id: str, sequence: int) -> str:
        return self._devices[device_id].stored[sequence].event.hash

    def is_confirmed(self, event: DeviceEvent) -> bool:
        """The other holder's device has reported the same hand-off."""
        stored = self._find(event)
        return stored is not None and stored.confirmed

    def _find(self, event: DeviceEvent) -> _Stored | None:
        return next(
            (
                stored
                for registration in self._devices.values()
                for stored in registration.stored.values()
                if stored.event.hash == event.hash
            ),
            None,
        )

    def close_gap(self, device_id: str, reason: str, decided_by: str) -> GapDecision:
        """Give up on the first missing numbers, so the events behind them are judged."""
        registration = self._devices[device_id]
        first_missing = registration.judged_through + 1
        behind = min((n for n in registration.stored if n > first_missing), default=None)
        if behind is None:
            raise LookupError("no event waits behind a missing number")
        if self._clock.now_ms() - registration.stored[behind].received_at_ms < GAP_ALERT_MS:
            raise ValueError("the missing events may still come")
        decision = GapDecision(device_id, tuple(range(first_missing, behind)), reason, decided_by)
        self.gap_decisions.append(decision)
        registration.closed.update(decision.missing)
        registration.judged_through = behind - 1
        self._judge_in_order(registration)
        return decision

    def exchange(self, request: SyncRequest) -> BatchAck:
        batch = request.batch
        registration = self._devices.get(batch.device_id)
        if registration is None:
            raise BatchRefusedError("unknown device")
        if not registration.public_key.verifies(request.message, request.signature):
            raise BatchRefusedError("not signed by this device")
        self._batch_count += 1
        numbered = list(zip(registration.numbers(batch.events), batch.events, strict=True))
        repeats = [self._receive(registration, number, event) for number, event in numbered]
        self._judge_in_order(registration)
        conflicts = [
            number
            for number, event in numbered
            if number in registration.stored
            and registration.stored[number].event.hash != event.hash
        ]
        for (number, event), repeat in zip(numbered, repeats, strict=True):
            verdict = repeat or registration.stored[number or 0].verdict
            self.arrivals.append(Arrival(self._batch_count, event, verdict))
        return BatchAck(
            batch_id=batch.batch_id,
            device_id=batch.device_id,
            acknowledged_through=registration.judged_through,
            conflict_at=min(conflicts, default=None),
            device_status=registration.device.status_at_receipt,
        )

    def settle(self) -> None:
        """Judge waiting events again, as the job that closes the pending window would."""
        self._recheck(tuple(self._pending))

    def _receive(
        self, registration: _Registration, number: int | None, event: DeviceEvent
    ) -> Verdict | None:
        """Store a new number and return None, or judge an event that gets no number."""
        if number is None:
            if _read(event) is None:
                return Verdict("QUARANTINED", "MALFORMED")
            return Verdict("QUARANTINED", "BAD_SIGNATURE", ("FLAG_DEVICE",))
        if number in registration.closed:
            return Verdict("QUARANTINED", "GAP_CLOSED")
        held = registration.stored.get(number)
        readable = _read(event) is not None
        if held is None:
            registration.stored[number] = _Stored(
                event, readable, self._clock.now_ms(), registration.device
            )
            return None
        if not readable or parse_payload(event.kind, event.payload) is None:
            return Verdict("QUARANTINED", "MALFORMED")
        decision = judge_envelope(
            Receipt(
                sequence=number,
                signature_valid=registration.accepts(event),
                prev_hash_matches=self._links(registration, number, event),
                sequence_status=(
                    "SAME_EVENT" if held.event.hash == event.hash else "DIFFERENT_EVENT"
                ),
                received_at_ms=self._clock.now_ms(),
                previous_effective_at_ms=None,
            ),
            registration.device,
        )
        if decision is None:
            raise AssertionError("a taken number always has an outcome")
        return Verdict.of(decision)

    @staticmethod
    def _links(registration: _Registration, number: int, event: DeviceEvent) -> bool:
        expected = registration.hash_before(number)
        return expected is None or expected == event.prev_hash

    def _judge_in_order(self, registration: _Registration) -> None:
        while (stored := registration.stored.get(registration.judged_through + 1)) is not None:
            self._judge(registration, registration.judged_through + 1, stored)
            registration.judged_through += 1

    def _judge(self, registration: _Registration, number: int, stored: _Stored) -> None:
        event = stored.event
        if not stored.readable:
            stored.verdict = Verdict("QUARANTINED", "MALFORMED")
            return
        stored.receipt = Receipt(
            sequence=number,
            signature_valid=registration.accepts(event),
            prev_hash_matches=self._links(registration, number, event),
            sequence_status="NEW",
            received_at_ms=stored.received_at_ms,
            previous_effective_at_ms=registration.effective_at_ms,
        )
        payload = parse_payload(event.kind, event.payload)
        if payload is None:
            decision = Decision("QUARANTINED", "MALFORMED")
        elif isinstance(payload, Movement):
            stored.custody = payload.to_rule(_custody_kind(event.kind), event.occurred_at_ms)
            stored.paper = payload if isinstance(payload, Manual) else None
            context = self._context(stored.custody, stored)
            decision = judge_event(stored.custody, stored.receipt, context)
        else:
            decision = judge_envelope(stored.receipt, stored.device) or Decision("APPLY")
        stored.verdict = Verdict.of(decision).flagged(
            *self._own_flags(registration, number, stored)
        )
        if decision.outcome != "QUARANTINED":
            registration.effective_at_ms = effective_time_ms(
                event.occurred_at_ms, stored.receipt, self._settings.clock_skew_ms
            )
        self._follow_up(stored, decision)

    @staticmethod
    def _own_flags(
        registration: _Registration, number: int, stored: _Stored
    ) -> tuple[ServerFlag, ...]:
        flags: list[ServerFlag] = []
        if number - 1 in registration.closed:
            flags.append("AFTER_GAP")
        if stored.paper is not None:
            age_ms = stored.received_at_ms - stored.paper.stated_at_ms
            if not 0 <= age_ms <= PAPER_MAX_AGE_MS:
                flags.append("STATED_TIME_SUSPECT")
        return tuple(flags)

    def _follow_up(self, stored: _Stored, decision: Decision) -> None:
        if stored.custody is None:
            return
        if "CONFIRMS_PAIR" in decision.flags:
            self._applied[stored.custody.handover_id, stored.custody.parcel_id].confirmed = True
        if decision.outcome == "PENDING":
            self._pending.append(stored)
        elif decision.outcome == "APPLY":
            self._apply(stored, stored.custody, decision)
            self._recheck_parcel(stored.custody.parcel_id)

    def _apply(self, stored: _Stored, event: CustodyEvent, decision: Decision) -> None:
        if decision.movement is None or decision.reported_by is None or stored.receipt is None:
            raise AssertionError("an applied event always names its movement and reporter")
        effective_at_ms = effective_time_ms(
            event.occurred_at_ms, stored.receipt, self._settings.clock_skew_ms
        )
        if effective_at_ms is None:
            raise AssertionError("an applied event always has a usable time")
        record = self._parcels[event.parcel_id]
        effective = replace(event, occurred_at_ms=effective_at_ms)
        record.take(effective, decision.movement, stored.device.id)
        self._applied[event.handover_id, event.parcel_id] = stored
        self._handovers[event.handover_id, event.parcel_id] = AppliedHandover(
            event.kind,
            event.handover_id,
            event.parcel_id,
            stored.device.id,
            decision.reported_by,
            event.from_holder,
            event.to_holder,
        )
        if event.grant_id is not None:
            self._grants[event.grant_id] = replace(
                self._grants[event.grant_id],
                consumed=True,
                consumed_handover_id=event.handover_id,
            )

    def _recheck_parcel(self, parcel_id: str) -> None:
        waiting = [
            stored
            for stored in self._pending
            if stored.custody and stored.custody.parcel_id == parcel_id
        ]
        self._recheck(waiting)

    def _recheck(self, waiting: Sequence[_Stored]) -> None:
        for stored in waiting:
            if stored not in self._pending or stored.custody is None or stored.receipt is None:
                continue
            decision = rejudge_pending_event(
                stored.custody,
                stored.receipt,
                self._context(stored.custody, stored),
                self._clock.now_ms(),
            )
            if decision.outcome == "PENDING":
                continue
            self._pending.remove(stored)
            stored.verdict = Verdict.of(decision)
            self._follow_up(stored, decision)

    def _context(self, event: CustodyEvent, stored: _Stored) -> CustodyContext:
        record = self._parcels.get(event.parcel_id)
        printed = record.paper_codes.get(event.handover_id) if record else None
        return CustodyContext(
            device=stored.device,
            parcel=record.parcel if record else None,
            leg_kind=record.legs.get(event.leg_id or "") if record else None,
            grant=self._grants.get(event.grant_id or ""),
            paper_code_valid=(
                printed is not None
                and stored.paper is not None
                and printed == stored.paper.paper_code
            ),
            applied_handover=self._handovers.get((event.handover_id, event.parcel_id)),
            settings=self._settings,
        )


def _custody_kind(kind: str) -> EventKind:
    if kind not in CUSTODY_PAYLOADS:
        raise AssertionError("not a custody kind")
    return kind  # type: ignore[return-value]
