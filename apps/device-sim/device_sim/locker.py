from collections.abc import Mapping
from dataclasses import dataclass
from typing import Literal

from device_sim.cabinet import Cabinet, PowerSupply
from device_sim.commands import CommandGate, CommandRate
from device_sim.device import SimulatedDevice
from device_sim.errors import PowerLostError
from device_sim.messages import CommandReply, DeviceCommand, GrantRecord, ReplyOutcome, ReplyReason
from device_sim.payloads import (
    CodeRejected,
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


@dataclass(frozen=True)
class _Cause:
    grant: GrantRecord | None = None
    command_id: str | None = None

    @property
    def grant_id(self) -> str | None:
        return self.grant.grant_id if self.grant else None


class LockerController:
    """A locker's controller: a signed-log device wired to doors, a keypad and a battery."""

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
        verification = self.device.vault.check_keypad(entry)
        if verification.outcome != "ACCEPTED" or verification.grant_id is None:
            rejected = CodeRejected(
                reason="KEYPAD_LOCKED" if verification.outcome == "KEYPAD_LOCKED" else "WRONG_CODE"
            )
            self.device.record("CODE_REJECTED", rejected)
            return KeypadResult(verification.outcome)
        grant = self.device.vault.find(verification.grant_id)
        if grant is None or grant.compartment_id is None:
            raise LookupError("a locker grant always names a compartment")
        if grant.purpose == "HANDOVER":
            self.device.record_grant_use(grant)
        opened = self._open(grant.compartment_id, _Cause(grant=grant))
        if grant.purpose == "HANDOVER" and opened == "LOCK_DID_NOT_MOVE":
            self._record_put_back(grant)
        return KeypadResult("ACCEPTED", grant.compartment_id, opened)

    def exchange(self, command: DeviceCommand) -> CommandReply:
        """Receive one signed command and answer it."""
        self._require_running()
        refusal = self._gate.admit(command, command.compartment_id in self.cabinet.compartments)
        if refusal is not None:
            if refusal.starts_flood:
                self.device.record("TAMPER", Tamper(reason="COMMAND_FLOOD"))
            return self._reply(command, refusal.outcome, refusal.reason, refusal.first_outcome)
        if command.action == "REPORT_DOOR":
            reply = self._reply(command, "DOOR_REPORT")
        else:
            opened = self._open(command.compartment_id, _Cause(command_id=command.command_id))
            reply = (
                self._reply(command, "ACKED")
                if opened == "OPENED"
                else self._reply(command, "FAILED", opened)
            )
        self._gate.settle(command, reply)
        return reply

    def close_door(self, compartment_id: str) -> None:
        """Someone pushes the door shut."""
        compartment = self.cabinet[compartment_id]
        was_seen_open = compartment.read_door() == "OPEN"
        compartment.is_open = False
        if self._is_running() and was_seen_open:
            self._door_closed(compartment_id)

    def force_door(self, compartment_id: str) -> None:
        """A door opens although nothing told it to."""
        compartment = self.cabinet[compartment_id]
        compartment.is_open = True
        if self._is_running() and compartment.read_door() == "OPEN":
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
        interrupted = self._interrupted_pickups()
        self._poll_doors(interrupted)
        self._close_interrupted(interrupted)
        self.heartbeat(booted=True)

    def _load(self) -> None:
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

    def _open(self, compartment_id: str, cause: _Cause) -> OpenResult:
        compartment = self.cabinet[compartment_id]
        result: OpenResult
        if not any(compartment.pulse_lock() for _ in range(LOCK_ATTEMPTS)):
            result = "LOCK_DID_NOT_MOVE"
        elif compartment.read_door() != "OPEN":
            result = "DOOR_NOT_SEEN_OPEN"
        else:
            self.device.record(
                "DOOR_OPENED",
                DoorOpened(
                    compartment_id=compartment_id,
                    cause="GRANT" if cause.grant else "COMMAND",
                    grant_id=cause.grant_id,
                    command_id=cause.command_id,
                ),
            )
            return "OPENED"
        self.device.record(
            "OPEN_FAILED",
            OpenFailed(
                compartment_id=compartment_id,
                reason=result,
                grant_id=cause.grant_id,
                command_id=cause.command_id,
            ),
        )
        return result

    def _door_closed(self, compartment_id: str) -> None:
        opened = self._last_door_event(compartment_id)
        occupied = self.cabinet.read_occupied(compartment_id)
        closed = self.device.record(
            "DOOR_CLOSED", DoorClosed(compartment_id=compartment_id, occupied=occupied)
        )
        if opened is None or opened.kind != "DOOR_OPENED" or not opened.payload["grant_id"]:
            return
        grant = self.device.vault.find(opened.payload["grant_id"])
        if grant is None:
            return
        if grant.purpose == "DEPOSIT" and occupied is not False:
            self._record_deposit(
                grant,
                DoorProof(
                    opened_sequence=opened.sequence,
                    closed_sequence=closed.sequence,
                    occupied=occupied,
                ),
            )
        elif grant.purpose == "HANDOVER" and occupied:
            self._record_put_back(grant)

    def _record_deposit(self, grant: GrantRecord, door: DoorProof) -> None:
        self.device.record(
            "DEPOSIT",
            Deposit(
                parcel_id=grant.parcel_id,
                leg_id=grant.leg_id,
                from_holder=grant.from_holder,
                to_holder=grant.to_holder,
                handover_id=grant.handover_id,
                grant_id=grant.grant_id,
                door=door,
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

    def _poll_doors(self, interrupted: Mapping[str, GrantRecord]) -> None:
        for compartment_id, compartment in self.cabinet.compartments.items():
            last = self._last_door_event(compartment_id)
            logged_open = last is not None and last.kind == "DOOR_OPENED"
            seen_open = compartment.read_door() == "OPEN"
            if seen_open and not logged_open:
                grant = interrupted.get(compartment_id)
                self.device.record(
                    "DOOR_OPENED",
                    DoorOpened(
                        compartment_id=compartment_id,
                        cause="FOUND_AT_BOOT",
                        grant_id=grant.grant_id if grant else None,
                    ),
                )
            elif logged_open and not seen_open:
                self._door_closed(compartment_id)

    def _interrupted_pickups(self) -> dict[str, GrantRecord]:
        """Pickups written just before the power went, with no word on their door since."""
        events = self.device.log.events
        answered = {
            event.payload.get("grant_id")
            for event in events
            if event.kind in ("DOOR_OPENED", "OPEN_FAILED")
        }
        grants = [
            self.device.vault.find(event.payload["grant_id"])
            for event in events
            if event.kind == "HANDOVER" and event.payload["grant_id"] not in answered
        ]
        return {grant.compartment_id: grant for grant in grants if grant and grant.compartment_id}

    def _close_interrupted(self, interrupted: Mapping[str, GrantRecord]) -> None:
        for compartment_id, grant in interrupted.items():
            if self.cabinet[compartment_id].read_door() == "OPEN":
                continue
            self.device.record(
                "OPEN_FAILED",
                OpenFailed(
                    compartment_id=compartment_id, reason="POWER_LOST", grant_id=grant.grant_id
                ),
            )
            if self.cabinet.read_occupied(compartment_id):
                self._record_put_back(grant)

    def _last_door_event(self, compartment_id: str) -> DeviceEvent | None:
        return next(
            (
                event
                for event in reversed(self.device.log.events)
                if event.kind in ("DOOR_OPENED", "DOOR_CLOSED")
                and event.payload["compartment_id"] == compartment_id
            ),
            None,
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
