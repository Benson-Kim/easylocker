from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Literal

from device_sim.cabinet import Cabinet, PowerSupply
from device_sim.commands import CommandGate, CommandRate
from device_sim.device import SimulatedDevice
from device_sim.door_sessions import DoorSession, DoorSessions
from device_sim.errors import PowerLostError, WrongReporterError
from device_sim.messages import CommandReply, DeviceCommand, GrantRecord, ReplyOutcome, ReplyReason
from device_sim.payloads import (
    CodeAccepted,
    CodeRejected,
    ContentsUnknown,
    Deposit,
    DoorClosed,
    DoorOpened,
    DoorProof,
    Heartbeat,
    HolderRef,
    OpenFailed,
    PutBack,
    Tamper,
)
from device_sim.wire import DeviceEvent
from easylocker_rules import CodeEntry
from easylocker_rules.handover_code import KeypadOutcome

OpenResult = Literal["OPENED", "LOCK_DID_NOT_MOVE", "DOOR_NOT_SEEN_OPEN"]
LOCK_ATTEMPTS = 2


@dataclass(frozen=True)
class KeypadResult:
    outcome: KeypadOutcome
    compartment_id: str | None = None
    opened: OpenResult | None = None


class LockerController:
    """A locker's controller: a signed-log device wired to doors, a keypad and a battery.

    Every opening is a durable session, stored before the lock moves. Whatever ends it is stored
    in the same record as its events, so a power cut leaves the session open for the next boot.
    """

    def __init__(
        self,
        device: SimulatedDevice,
        cabinet: Cabinet,
        power: PowerSupply,
        command_rate: CommandRate | None = None,
    ) -> None:
        self.device = device
        self.cabinet = cabinet
        self.power = power
        self._rate = command_rate or CommandRate()
        self._load()

    def enter_code(self, entry: CodeEntry) -> KeypadResult:
        """A person types a phone suffix and a code. Works with no network at all."""
        self._require_running()
        with self.device.one_record():
            verification = self.device.vault.check_keypad(entry)
            if verification.outcome != "ACCEPTED" or verification.grant_id is None:
                locked = verification.outcome == "KEYPAD_LOCKED"
                self.device.record(
                    "CODE_REJECTED",
                    CodeRejected(reason="KEYPAD_LOCKED" if locked else "WRONG_CODE"),
                )
                return KeypadResult(verification.outcome)
            grant = self.device.vault.find(verification.grant_id)
            if grant is None or grant.compartment_id is None:
                raise LookupError("a locker grant always names a compartment")
            self.device.record(
                "CODE_ACCEPTED",
                CodeAccepted(compartment_id=grant.compartment_id, grant_id=grant.grant_id),
            )
            session = self._begin(DoorSession(grant.compartment_id, grant=grant))
        with self._after_pulse(session) as result:
            return KeypadResult("ACCEPTED", grant.compartment_id, result)

    def exchange(self, command: DeviceCommand) -> CommandReply:
        """Receive one signed command and answer it."""
        self._require_running()
        with self.device.one_record():
            refusal = self._gate.admit(command, command.compartment_id in self.cabinet.compartments)
            if refusal is not None:
                if refusal.starts_flood:
                    self.device.record("TAMPER", Tamper(reason="COMMAND_FLOOD"))
                return self._reply(command, refusal.outcome, refusal.reason, refusal.first_outcome)
            if command.action == "REPORT_DOOR":
                return self._settled(command, self._reply(command, "DOOR_REPORT"))
            session = self._begin(
                DoorSession(command.compartment_id, command_id=command.command_id)
            )
        with self._after_pulse(session) as result:
            return self._settled(command, self._opened_reply(command, result))

    def close_door(self, compartment_id: str) -> None:
        """Someone pushes the door shut."""
        compartment = self.cabinet[compartment_id]
        was_seen_open = compartment.read_door() == "OPEN"
        compartment.is_open = False
        if self._is_running() and was_seen_open and not self.device.stopped:
            self._door_closed(compartment_id)

    def force_door(self, compartment_id: str) -> None:
        """A door opens although nothing told it to."""
        compartment = self.cabinet[compartment_id]
        compartment.is_open = True
        if self._is_running() and not self.device.stopped and compartment.read_door() == "OPEN":
            self.device.record(
                "DOOR_OPENED", DoorOpened(compartment_id=compartment_id, cause="UNCOMMANDED")
            )
            self.device.record(
                "TAMPER", Tamper(reason="DOOR_OPENED_UNCOMMANDED", compartment_id=compartment_id)
            )

    def heartbeat(self, *, booted: bool = False) -> DeviceEvent:
        self._require_running()
        return self.device.record(
            "HEARTBEAT",
            Heartbeat(
                battery_pct=self.power.battery_pct,
                mains=self.power.mains,
                unsynced=len(self.device.log.unacknowledged()),
                booted=booted,
                open_compartment_ids=self.cabinet.seen_open(),
            ),
        )

    def set_mains(self, present: bool) -> None:
        self.power.set_mains(present, self._world_ms())

    def lose_power(self) -> None:
        self.device.flash.cut_power()

    def reboot(self) -> None:
        """Power returns: reload from flash, poll every door, finish what was cut short."""
        self.power.run_until(self._world_ms())
        self.device.reboot()
        self._load()
        if self.device.stopped:
            return
        for compartment_id in self.cabinet.compartments:
            self._resume(compartment_id)
        self.heartbeat(booted=True)

    def _load(self) -> None:
        self._sessions = DoorSessions(self.device.state)
        self._gate = CommandGate(
            self.device.device_id,
            self.device.platform_key,
            self.device.state,
            self.device.clock,
            self._rate,
        )

    def _world_ms(self) -> int:
        return self.device.world_now_ms()

    def _is_running(self) -> bool:
        self.power.run_until(self._world_ms())
        if self.power.is_flat:
            self.device.flash.cut_power()
        return self.device.flash.powered

    def _require_running(self) -> None:
        if not self._is_running():
            raise PowerLostError("the controller has no power")
        if self.device.stopped:
            raise WrongReporterError("this controller was told to stop")

    def _begin(self, session: DoorSession) -> DoorSession:
        """Store that this door is about to be told to open."""
        unfinished = self._sessions.find(session.compartment_id)
        if unfinished is not None and unfinished.grant is not None:
            if session.grant is None:
                return unfinished.opened_again_by(session.command_id)
            self._contents_unknown(unfinished.grant, "ANOTHER_CODE_USED")
        self._sessions.save(session)
        return session

    @contextmanager
    def _after_pulse(self, session: DoorSession) -> Iterator[OpenResult]:
        """Drive the lock, then store what was seen together with whatever the caller adds."""
        compartment = self.cabinet[session.compartment_id]
        moved = any(compartment.pulse_lock() for _ in range(LOCK_ATTEMPTS))
        with self.device.one_record():
            if moved and compartment.read_door() == "OPEN":
                self._seen_open(session, "GRANT" if session.command_id is None else "COMMAND")
                yield "OPENED"
            elif moved:
                self._open_failed(session, "DOOR_NOT_SEEN_OPEN")
                if session.grant is not None:
                    self._contents_unknown(session.grant, "DOOR_NOT_SEEN_OPEN")
                    self._sessions.end(session.compartment_id)
                yield "DOOR_NOT_SEEN_OPEN"
            else:
                self._open_failed(session, "LOCK_DID_NOT_MOVE")
                yield "LOCK_DID_NOT_MOVE"

    def _seen_open(
        self, session: DoorSession, cause: Literal["GRANT", "COMMAND", "FOUND_AT_BOOT"]
    ) -> None:
        opened = self.device.record(
            "DOOR_OPENED",
            DoorOpened(
                compartment_id=session.compartment_id,
                cause=cause,
                grant_id=session.grant_id if session.command_id is None else None,
                command_id=session.command_id,
            ),
        )
        grant = session.grant
        if grant is not None and grant.purpose == "HANDOVER" and session.opened_sequence is None:
            self.device.record_grant_use(grant)
        self._sessions.save(session.seen_open(opened.sequence))

    def _open_failed(
        self,
        session: DoorSession,
        reason: Literal["LOCK_DID_NOT_MOVE", "DOOR_NOT_SEEN_OPEN", "POWER_LOST"],
    ) -> None:
        self.device.record(
            "OPEN_FAILED",
            OpenFailed(
                compartment_id=session.compartment_id,
                reason=reason,
                grant_id=session.grant_id if session.command_id is None else None,
                command_id=session.command_id,
            ),
        )
        if session.opened_sequence is None:
            self._sessions.end(session.compartment_id)

    def _door_closed(self, compartment_id: str) -> None:
        occupied = self.cabinet.read_occupied(compartment_id)
        session = self._sessions.find(compartment_id)
        with self.device.one_record():
            closed = self.device.record(
                "DOOR_CLOSED", DoorClosed(compartment_id=compartment_id, occupied=occupied)
            )
            if session is None:
                return
            grant = session.grant
            if grant is not None and grant.purpose == "DEPOSIT" and occupied is not False:
                self._record_deposit(grant, session.opened_sequence, closed.sequence, occupied)
            elif grant is not None and grant.purpose == "HANDOVER" and occupied:
                self._record_put_back(grant)
            self._sessions.end(compartment_id)

    def _resume(self, compartment_id: str) -> None:
        """Finish whatever the power cut interrupted at one door."""
        session = self._sessions.find(compartment_id)
        seen_open = self.cabinet[compartment_id].read_door() == "OPEN"
        with self.device.one_record():
            if session is None:
                self._catch_up(compartment_id, seen_open)
            elif seen_open and session.opened_sequence is None:
                self._seen_open(session, "FOUND_AT_BOOT")
            elif not seen_open and session.opened_sequence is not None:
                self._door_closed(compartment_id)
            elif not seen_open:
                self._resolve_unseen(session)

    def _catch_up(self, compartment_id: str, seen_open: bool) -> None:
        """A door nobody was using. Record only what differs from the log."""
        logged_open = self._was_logged_open(compartment_id)
        if seen_open and not logged_open:
            self.device.record(
                "DOOR_OPENED", DoorOpened(compartment_id=compartment_id, cause="FOUND_AT_BOOT")
            )
        elif logged_open and not seen_open:
            self._door_closed(compartment_id)

    def _resolve_unseen(self, session: DoorSession) -> None:
        """The power went around the pulse and the door is shut, so only the contents can tell."""
        grant = session.grant
        occupied = self.cabinet.read_occupied(session.compartment_id)
        if grant is None:
            self._open_failed(session, "POWER_LOST")
        elif occupied is None:
            self._open_failed(session, "POWER_LOST")
            self._contents_unknown(grant, "POWER_LOST")
        elif occupied is not (grant.purpose == "DEPOSIT"):
            self._open_failed(session, "POWER_LOST")
        elif grant.purpose == "DEPOSIT":
            self._record_deposit(grant, None, None, occupied)
        else:
            self.device.record_grant_use(grant)
        self._sessions.end(session.compartment_id)

    def _contents_unknown(
        self,
        grant: GrantRecord,
        reason: Literal["DOOR_NOT_SEEN_OPEN", "POWER_LOST", "ANOTHER_CODE_USED"],
    ) -> None:
        compartment_id = str(grant.compartment_id)
        self.device.record(
            "CONTENTS_UNKNOWN",
            ContentsUnknown(
                compartment_id=compartment_id,
                grant_id=grant.grant_id,
                parcel_id=grant.parcel_id,
                reason=reason,
                occupied=self.cabinet.read_occupied(compartment_id),
            ),
        )

    def _record_deposit(
        self, grant: GrantRecord, opened: int | None, closed: int | None, occupied: bool | None
    ) -> None:
        self.device.record(
            "DEPOSIT",
            Deposit(
                parcel_id=grant.parcel_id,
                leg_id=grant.leg_id,
                from_holder=grant.from_holder,
                to_holder=grant.to_holder,
                handover_id=grant.handover_id,
                grant_id=grant.grant_id,
                door=DoorProof(opened_sequence=opened, closed_sequence=closed, occupied=occupied),
            ),
        )

    def _record_put_back(self, grant: GrantRecord) -> None:
        self.device.record(
            "PUT_BACK",
            PutBack(
                parcel_id=grant.parcel_id,
                leg_id=grant.leg_id,
                from_holder=grant.to_holder,
                to_holder=HolderRef(kind="COMPARTMENT", id=str(grant.compartment_id)),
                handover_id=self.device.new_id(),
                item_inside=True,
            ),
        )

    def _was_logged_open(self, compartment_id: str) -> bool:
        last = next(
            (
                event
                for event in reversed(self.device.log.events)
                if event.kind in ("DOOR_OPENED", "DOOR_CLOSED")
                and event.payload["compartment_id"] == compartment_id
            ),
            None,
        )
        return last is not None and last.kind == "DOOR_OPENED"

    def _settled(self, command: DeviceCommand, reply: CommandReply) -> CommandReply:
        self._gate.settle(command, reply)
        return reply

    def _opened_reply(self, command: DeviceCommand, result: OpenResult) -> CommandReply:
        if result == "OPENED":
            return self._reply(command, "ACKED")
        return self._reply(
            command, "FAILED" if result == "LOCK_DID_NOT_MOVE" else "UNKNOWN", result
        )

    def _reply(
        self,
        command: DeviceCommand,
        outcome: ReplyOutcome,
        reason: ReplyReason | None = None,
        first_outcome: ReplyOutcome | None = None,
    ) -> CommandReply:
        known = command.compartment_id in self.cabinet.compartments
        genuine = reason not in ("BAD_SIGNATURE", "WRONG_DEVICE")
        return CommandReply(
            command_id=command.command_id,
            device_id=self.device.device_id,
            outcome=outcome,
            reason=reason,
            first_outcome=first_outcome,
            door=self.cabinet[command.compartment_id].read_door() if known and genuine else None,
            answered_at_ms=self.device.clock.now_ms(),
        ).signed_with(self.device.signing_key)
