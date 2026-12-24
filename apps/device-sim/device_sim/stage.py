from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import asdict, dataclass, field
from types import MappingProxyType
from typing import Any, Generic, Literal

from device_sim.audit import Defect, find_defects
from device_sim.cabinet import Cabinet, Compartment, PowerSupply
from device_sim.clock import DAY_MS, HOUR_MS, MINUTE_MS, WorldClock
from device_sim.device import DeviceIdentity, DeviceKind, Pairing, SimulatedDevice
from device_sim.entropy import SeededEntropy
from device_sim.errors import LinkUnreachableError, NoAnswerError
from device_sim.faults import DeviceFault, Fault, FaultyLink, LinkFault, LockerFault
from device_sim.locker import LockerController
from device_sim.messages import CommandReply, DeviceCommand, GrantRecord
from device_sim.payloads import HolderRef, Movement
from device_sim.platform_desk import PlatformDesk
from device_sim.reference_server import (
    DEFAULT_SETTINGS,
    GAP_ALERT_MS,
    PAPER_MAX_AGE_MS,
    ParcelRecord,
    ReferenceServer,
    ServerFlag,
    ServerReason,
    Verdict,
)
from device_sim.requests import SyncRequest
from device_sim.signing import Algorithm, PublicKey, SigningKey
from device_sim.transport import Link, RequestT, ResponseT
from device_sim.wire import BatchAck, DeviceEvent, DeviceStanding, EventBatch
from easylocker_rules import CodeEntry, Grant, Parcel, generate_tracking_number
from easylocker_rules.custody import GrantPurpose, LegKind, ParcelState

FORMAT_VERSION = 3
FIRST_MIDNIGHT_MS = 1_799_010_000_000
"""00:00 on Monday 4 January 2027 in Nairobi."""

APPLIED = Verdict("APPLY")
UNCONFIRMED = Verdict("APPLY", None, ("UNCONFIRMED",))
CONFIRMS = Verdict("DUPLICATE", None, ("CONFIRMS_PAIR",))
RESENT = Verdict("DUPLICATE")
WAITS_FOR_HOLDER = Verdict("PENDING")
WAITS_FOR_NUMBER = Verdict("RECEIVED")

CommandState = Literal[
    "SENT", "ACKED", "DOOR_OPENED", "DOOR_CLOSED", "FAILED", "OUTCOME_UNKNOWN", "TIMED_OUT"
]


_ALG_OF_KIND: Mapping[DeviceKind, Algorithm] = MappingProxyType(
    {
        "field_phone": "ed25519",
        "desk": "ed25519",
        "locker_controller": "p256",
        "operations": "ed25519",
    }
)


def applied(*flags: ServerFlag) -> Verdict:
    return Verdict("APPLY", None, flags)


def conflict(reason: ServerReason, *flags: ServerFlag) -> Verdict:
    return Verdict("CONFLICT", reason, flags)


def quarantined(reason: ServerReason, *flags: ServerFlag) -> Verdict:
    return Verdict("QUARANTINED", reason, flags)


def rider(entropy: SeededEntropy) -> HolderRef:
    return HolderRef(kind="RIDER", id=entropy.uuid())


@dataclass(frozen=True)
class Unit:
    """A device together with the platform's side of it."""

    name: str
    device: SimulatedDevice
    platform: PlatformDesk
    holder: HolderRef


@dataclass(frozen=True)
class LockerUnit(Unit):
    controller: LockerController

    def door(self, number: int) -> str:
        return next(
            compartment.compartment_id
            for compartment in self.controller.cabinet.compartments.values()
            if compartment.number == number
        )

    def door_holder(self, number: int) -> HolderRef:
        return HolderRef(kind="COMPARTMENT", id=self.door(number))


@dataclass(frozen=True)
class ParcelUnit:
    parcel_id: str
    tracking_number: str
    leg_id: str
    handover_id: str
    paper_code: str
    seller: HolderRef
    recipient: HolderRef


@dataclass(frozen=True)
class IssuedCode:
    record: GrantRecord
    entry: CodeEntry


@dataclass(frozen=True)
class _Expected:
    event: DeviceEvent
    arrivals: tuple[Verdict, ...]
    final: Verdict
    confirmed: bool


@dataclass
class _Recorder(Generic[RequestT, ResponseT]):
    inner: Link[RequestT, ResponseT]
    note: Callable[[RequestT, ResponseT], None]

    def exchange(self, request: RequestT) -> ResponseT:
        response = self.inner.exchange(request)
        self.note(request, response)
        return response


@dataclass
class Stage:
    """Where a scenario plays: true time, devices, a reference server and the record of it all."""

    seed: str
    clock: WorldClock = field(default_factory=lambda: WorldClock(FIRST_MIDNIGHT_MS + 7 * HOUR_MS))

    def __post_init__(self) -> None:
        self.entropy = SeededEntropy(self.seed)
        self.server = ReferenceServer(self.clock)
        self.received: list[tuple[int, EventBatch]] = []
        self.paired: list[tuple[SimulatedDevice, PlatformDesk]] = []
        self.issued: list[IssuedCode] = []
        self._ids = self.entropy.child("ids")
        self._faults = self.entropy.child("faults")
        self._keys: dict[str, PublicKey] = {}
        self._lines: list[dict[str, Any]] = []
        self._expected: dict[str, _Expected] = {}
        self._expected_parcels: list[tuple[str, ParcelState, HolderRef]] = []
        self._faults_in_play: list[Fault] = []
        self._line(
            "settings",
            **asdict(DEFAULT_SETTINGS),
            gap_alert_ms=GAP_ALERT_MS,
            paper_max_age_ms=PAPER_MAX_AGE_MS,
        )

    def at(self, hour: int, minute: int = 0, day: int = 0) -> None:
        """Move true time to an hour in Nairobi, counted from the first day."""
        self.clock.advance_to(
            FIRST_MIDNIGHT_MS + day * DAY_MS + hour * HOUR_MS + minute * MINUTE_MS
        )

    def break_device(self, unit: Unit, fault: DeviceFault) -> None:
        fault.apply(unit.device)
        self._faults_in_play.append(fault)

    def break_locker(self, unit: LockerUnit, fault: LockerFault) -> None:
        fault.apply(unit.controller)
        self._faults_in_play.append(fault)

    def fault_entropy(self, label: str) -> SeededEntropy:
        return self._faults.child(label)

    def location(self) -> HolderRef:
        return HolderRef(kind="LOCATION", id=self._ids.uuid())

    def phone(self, name: str) -> Unit:
        holder = rider(self._ids)
        identity = DeviceIdentity(self._ids.uuid(), "field_phone", rider_id=holder.id)
        return Unit(name, *self._pair(name, identity), holder)

    def desk(self, name: str, at: HolderRef | None = None) -> Unit:
        holder = at or self.location()
        identity = DeviceIdentity(self._ids.uuid(), "desk", location_id=holder.id)
        return Unit(name, *self._pair(name, identity), holder)

    def operations(self, name: str) -> Unit:
        holder = HolderRef(kind="OPERATOR", id="platform")
        identity = DeviceIdentity(self._ids.uuid(), "operations")
        return Unit(name, *self._pair(name, identity), holder)

    def locker(self, name: str, doors: int = 4, has_occupancy_sensor: bool = True) -> LockerUnit:
        site = self.location()
        compartments = [Compartment(self._ids.uuid(), number) for number in range(1, doors + 1)]
        identity = DeviceIdentity(
            self._ids.uuid(),
            "locker_controller",
            location_id=site.id,
            compartment_ids=frozenset(door.compartment_id for door in compartments),
        )
        device, platform = self._pair(name, identity)
        controller = LockerController(
            device,
            Cabinet(compartments, has_occupancy_sensor),
            PowerSupply(self.clock.now_ms()),
        )
        return LockerUnit(name, device, platform, site, controller)

    def parcel(
        self,
        state: ParcelState,
        holder: HolderRef | None = None,
        destination: HolderRef | None = None,
        leg_kind: LegKind = "LINE_HAUL",
    ) -> ParcelUnit:
        """Without a holder the seller still has it, or the recipient if it is delivered."""
        parcel_id = self._ids.uuid()
        unit = ParcelUnit(
            parcel_id=parcel_id,
            tracking_number=generate_tracking_number(self._ids.below),
            leg_id=self._ids.uuid(),
            handover_id=self._ids.uuid(),
            paper_code=self._ids.digits(8),
            seller=HolderRef(kind="SELLER", id=self._ids.uuid()),
            recipient=HolderRef(kind="RECIPIENT", id=parcel_id),
        )
        now = holder or (unit.recipient if state == "DELIVERED" else unit.seller)
        self.server.register_parcel(
            ParcelRecord(
                unit.parcel_id,
                Parcel(state, now.to_rule()),
                destination.to_rule() if destination else None,
                {unit.leg_id: leg_kind},
                {unit.handover_id: unit.paper_code},
            )
        )
        self._line(
            "parcel",
            parcel_id=unit.parcel_id,
            tracking_number=unit.tracking_number,
            state=state,
            holder=now.to_wire(),
            destination=destination.to_wire() if destination else None,
            legs=[{"leg_id": unit.leg_id, "kind": leg_kind}],
            planned_handover_id=unit.handover_id,
            paper_code=unit.paper_code,
        )
        return unit

    def issue(
        self,
        units: Sequence[Unit],
        parcel: ParcelUnit,
        purpose: GrantPurpose,
        from_holder: HolderRef,
        to_holder: HolderRef,
        compartment_id: str | None = None,
        valid_ms: int = 72 * HOUR_MS,
        offline_cap_ms: int = 72 * HOUR_MS,
    ) -> IssuedCode:
        """Create one code and arm it on every given device."""
        grant_id, handover_id = self._ids.uuid(), self._ids.uuid()
        entry = CodeEntry(self._ids.digits(6), self._ids.digits(4))
        now_ms = self.clock.now_ms()
        self.server.register_grant(
            Grant(
                id=grant_id,
                parcel_id=parcel.parcel_id,
                leg_id=parcel.leg_id,
                purpose=purpose,
                not_before_ms=now_ms,
                expires_at_ms=now_ms + valid_ms,
                offline_cap_ms=offline_cap_ms,
            )
        )
        self._line(
            "grant",
            grant_id=grant_id,
            parcel_id=parcel.parcel_id,
            leg_id=parcel.leg_id,
            purpose=purpose,
            not_before_ms=now_ms,
            expires_at_ms=now_ms + valid_ms,
            offline_cap_ms=offline_cap_ms,
        )
        records = [
            unit.platform.grant(
                grant_id=grant_id,
                entry=entry,
                purpose=purpose,
                valid_from_ms=now_ms,
                expires_at_ms=now_ms + valid_ms,
                parcel_id=parcel.parcel_id,
                leg_id=parcel.leg_id,
                handover_id=handover_id,
                from_holder=from_holder,
                to_holder=to_holder,
                compartment_id=compartment_id,
            )
            for unit in units
        ]
        for unit, record in zip(units, records, strict=True):
            self._push_grants(unit, arm=[record])
        code = IssuedCode(records[0], entry)
        self.issued.append(code)
        return code

    def revoke_grant(self, code: IssuedCode, reaches: Iterable[Unit] = ()) -> None:
        self.server.revoke_grant(code.record.grant_id)
        self._line("grant_revoked", grant_id=code.record.grant_id)
        for unit in reaches:
            self._push_grants(unit, revoke=[code.record.grant_id])

    def set_status(self, unit: Unit, status: DeviceStanding) -> None:
        point = self.server.set_device_status(unit.device.device_id, status)
        self._line(
            "device_status",
            device_id=unit.device.device_id,
            status=status,
            revoked_at_sequence=point,
        )

    def move(
        self,
        unit: Unit,
        parcel: ParcelUnit,
        from_holder: HolderRef,
        to_holder: HolderRef,
        handover_id: str | None = None,
    ) -> DeviceEvent:
        """Record a TRANSFER, by default for the hand-off the server planned."""
        return unit.device.record(
            "TRANSFER",
            Movement(
                parcel_id=parcel.parcel_id,
                leg_id=parcel.leg_id,
                from_holder=from_holder,
                to_holder=to_holder,
                handover_id=handover_id or parcel.handover_id,
            ),
        )

    def sync(
        self,
        unit: Unit,
        *faults: LinkFault[SyncRequest, BatchAck],
        batch_size: int = 50,
    ) -> bool:
        return self.sync_device(unit.device, *faults, batch_size=batch_size)

    def sync_device(
        self,
        device: SimulatedDevice,
        *faults: LinkFault[SyncRequest, BatchAck],
        batch_size: int = 50,
    ) -> bool:
        self._faults_in_play.extend(faults)
        link = FaultyLink(_Recorder(self.server, self._note_batch), faults)
        done = device.sync(link, batch_size)
        link.release()
        return done

    def deliver(self, unit: Unit, *events: DeviceEvent) -> BatchAck:
        """Send exactly these events in one batch, whatever the device itself would send."""
        batch = EventBatch(
            self._ids.uuid(), unit.device.device_id, self.clock.now_ms(), tuple(events)
        )
        request = unit.device.sign_batch(batch)
        return _Recorder(self.server, self._note_batch).exchange(request)

    def send(
        self,
        unit: LockerUnit,
        command: DeviceCommand,
        *faults: LinkFault[DeviceCommand, CommandReply],
    ) -> CommandReply | None:
        """Deliver a command. None means the platform got no answer."""
        self._faults_in_play.extend(faults)
        link = FaultyLink(_Recorder(unit.controller, self._note_command), faults)
        try:
            reply = link.exchange(command)
        except (LinkUnreachableError, NoAnswerError):
            reply = None
        self._line("command_answered", command_id=command.command_id, answered=reply is not None)
        return reply

    def close_pending_window(self) -> None:
        self.clock.advance(DEFAULT_SETTINGS.pending_window_ms)
        self._line("pending_window_closed")
        self.server.settle()

    def close_gap(self, unit: Unit, reason: str) -> None:
        """Support decides, after the alert, that the missing numbers will never come."""
        decision = self.server.close_gap(unit.device.device_id, reason, self._ids.uuid())
        self._line("gap_closed", **asdict(decision))

    def expect(
        self,
        event: DeviceEvent,
        *arrivals: Verdict,
        final: Verdict | None = None,
        confirmed: bool = False,
    ) -> None:
        """Declare the outcome each time the event arrives and the one that lasts.

        `confirmed` means that the other holder's device reports the same hand-off later. It
        changes the hand-off, not the outcome of this event.
        """
        self._expected[event.hash] = _Expected(event, arrivals, final or arrivals[0], confirmed)

    def expect_rest_applied(self, unit: Unit) -> None:
        """Every event of this device not declared yet arrives once and is accepted."""
        for event in unit.device.log.events:
            if event.hash not in self._expected:
                self.expect(event, APPLIED)

    def expect_parcel(self, parcel: ParcelUnit, state: ParcelState, holder: HolderRef) -> None:
        self._expected_parcels.append((parcel.parcel_id, state, holder))

    def expect_command(self, command: DeviceCommand, *states: CommandState) -> None:
        """Declare the states the server's unlock command passes through after REQUESTED."""
        self._line("expected_command", command_id=command.command_id, states=list(states))

    def defects(self) -> frozenset[Defect]:
        return find_defects(self.received, self._keys)

    def mismatches(self) -> list[str]:
        """Where the reference server and the declared outcomes disagree."""
        arrived: dict[str, list[Verdict]] = {}
        events: dict[str, DeviceEvent] = {}
        for arrival in self.server.arrivals:
            arrived.setdefault(arrival.event.hash, []).append(arrival.verdict)
            events[arrival.event.hash] = arrival.event
        problems = [
            f"sequence {events[key].sequence} {events[key].kind} arrived without a declared outcome"
            for key in arrived
            if key not in self._expected
        ]
        for key, expected in self._expected.items():
            label = f"sequence {expected.event.sequence} {expected.event.kind}"
            got = tuple(arrived.get(key, ()))
            if got != expected.arrivals:
                problems.append(f"{label}: declared {expected.arrivals}, judged {got}")
            final = self.server.final_verdict(expected.event)
            if final != expected.final:
                problems.append(f"{label}: declared final {expected.final}, judged {final}")
            if self.server.is_confirmed(expected.event) is not expected.confirmed:
                problems.append(f"{label}: declared confirmed={expected.confirmed}, is not")
        for parcel_id, state, holder in self._expected_parcels:
            parcel = self.server.parcel(parcel_id)
            if (parcel.state, parcel.holder) != (state, holder.to_rule()):
                problems.append(f"a parcel ended {parcel.state} with {parcel.holder.kind}")
        problems += [
            f"{type(fault).__name__} did nothing"
            for fault in self._faults_in_play
            if not fault.fired
        ]
        return problems

    def lines(self) -> list[dict[str, Any]]:
        expected_events = [
            {
                "type": "expected_event",
                "device_id": expected.event.device_id,
                "sequence": expected.event.sequence,
                "event_hash": expected.event.hash,
                "arrivals": [_verdict_line(verdict) for verdict in expected.arrivals],
                "final": _verdict_line(expected.final),
                "confirmed": expected.confirmed,
            }
            for expected in self._expected.values()
        ]
        expected_parcels = [
            {
                "type": "expected_parcel",
                "parcel_id": parcel_id,
                "state": state,
                "holder": holder.to_wire(),
            }
            for parcel_id, state, holder in self._expected_parcels
        ]
        return [*self._lines, *expected_events, *expected_parcels]

    def _pair(self, name: str, identity: DeviceIdentity) -> tuple[SimulatedDevice, PlatformDesk]:
        entropy = self.entropy.child(f"device/{name}")
        platform = PlatformDesk(identity.device_id, self.clock, entropy.child("platform"))
        pairing = Pairing(
            SigningKey.generate(entropy.child("signing-key"), _ALG_OF_KIND[identity.kind]),
            platform.verifier_key,
            platform.signing_key.public,
        )
        device = SimulatedDevice(identity, pairing, self.clock, entropy.child("own"))
        self.paired.append((device, platform))
        self._keys[identity.device_id] = device.public_key
        self.server.register_device(identity.to_rule(), device.public_key)
        self._line(
            "device",
            name=name,
            device_id=identity.device_id,
            kind=identity.kind,
            status="ACTIVE",
            key=_key_line(device.public_key),
            platform_key=_key_line(platform.signing_key.public),
            rider_id=identity.rider_id,
            location_id=identity.location_id,
            compartment_ids=sorted(identity.compartment_ids),
        )
        return device, platform

    def _push_grants(
        self, unit: Unit, arm: Sequence[GrantRecord] = (), revoke: Sequence[str] = ()
    ) -> None:
        batch = unit.platform.grant_batch(arm, revoke)
        acknowledged = unit.device.accept_grants(batch)
        self._line("grant_batch", batch=batch.to_wire(), acknowledged_through=acknowledged)

    def _note_batch(self, request: SyncRequest, ack: BatchAck) -> None:
        self.received.append((self.clock.now_ms(), request.batch))
        self._line(
            "batch",
            batch=request.batch.to_wire(),
            request_signature=request.signature,
            expected_ack=ack.to_wire(),
        )

    def _note_command(self, command: DeviceCommand, reply: CommandReply) -> None:
        self._line("command", command=command.to_wire(), reply=reply.to_wire())

    def _line(self, line_type: str, /, **values: Any) -> None:
        self._lines.append({"type": line_type, "at_ms": self.clock.now_ms(), **values})


def _key_line(key: PublicKey) -> dict[str, str]:
    return {"alg": key.alg, "key_id": key.key_id, "public_key": key.hex}


def _verdict_line(verdict: Verdict) -> dict[str, Any]:
    return {
        "outcome": verdict.outcome,
        "reason": verdict.reason,
        "flags": list(verdict.flags),
    }
