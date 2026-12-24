from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from types import MappingProxyType
from typing import Literal

from device_sim.clock import MINUTE_MS, Clock, DeviceClock
from device_sim.encoding import JsonObject
from device_sim.entropy import SeededEntropy
from device_sim.errors import (
    LinkUnreachableError,
    MessageRefusedError,
    NoAnswerError,
    WrongReporterError,
)
from device_sim.event_log import EventLog
from device_sim.grants import GrantVault
from device_sim.journal import DurableState, Flash, Journal
from device_sim.messages import GrantBatch, GrantRecord
from device_sim.payloads import PAYLOADS, CodeRejected, Movement, Payload
from device_sim.signing import PublicKey, SigningKey
from device_sim.transport import SyncLink
from device_sim.wire import DeviceEvent, DeviceStanding, EventBatch
from easylocker_rules import CodeEntry, Device, KeypadLimit
from easylocker_rules.custody import GrantPurpose
from easylocker_rules.handover_code import VerifyOutcome

DeviceKind = Literal["field_phone", "desk", "locker_controller", "operations"]

DEFAULT_KEYPAD_LIMIT = KeypadLimit(max_misses=5, lockout_ms=MINUTE_MS)
DEFAULT_BATCH_SIZE = 50

MOVEMENT_OF_PURPOSE: Mapping[GrantPurpose, str] = MappingProxyType(
    {
        "COLLECT": "COLLECT",
        "TRANSFER": "TRANSFER",
        "HANDOVER": "HANDOVER",
        "RETURN": "RETURN_HANDOVER",
    }
)


@dataclass(frozen=True)
class DeviceIdentity:
    device_id: str
    kind: DeviceKind
    rider_id: str | None = None
    location_id: str | None = None
    compartment_ids: frozenset[str] = frozenset()

    def to_rule(
        self, status: DeviceStanding = "ACTIVE", revoked_at_sequence: int | None = None
    ) -> Device:
        return Device(
            id=self.device_id,
            status_at_receipt=status,
            revoked_at_sequence=revoked_at_sequence,
            rider_id=self.rider_id,
            location_id=self.location_id,
            compartment_ids=self.compartment_ids,
            is_operations=self.kind == "operations",
        )


@dataclass(frozen=True)
class Pairing:
    """What a device receives once, when it is paired. The two secrets are unrelated."""

    signing_key: SigningKey
    verifier_key: bytes
    platform_key: PublicKey
    keypad_limit: KeypadLimit = DEFAULT_KEYPAD_LIMIT


@dataclass(frozen=True)
class CodeResult:
    outcome: VerifyOutcome
    event: DeviceEvent


class SimulatedDevice:
    def __init__(
        self,
        identity: DeviceIdentity,
        pairing: Pairing,
        world: Clock,
        entropy: SeededEntropy,
        flash: Flash | None = None,
    ) -> None:
        self.identity = identity
        self.clock = DeviceClock(world)
        self.flash = flash or Flash()
        self.ignores_revocation = False
        self._pairing = pairing
        self._world = world
        self._entropy = entropy
        self._load()

    @property
    def device_id(self) -> str:
        return self.identity.device_id

    @property
    def public_key(self) -> PublicKey:
        return self._pairing.signing_key.public

    @property
    def signing_key(self) -> SigningKey:
        return self._pairing.signing_key

    @property
    def platform_key(self) -> PublicKey:
        return self._pairing.platform_key

    @property
    def log(self) -> EventLog:
        return self._log

    @property
    def vault(self) -> GrantVault:
        return self._vault

    @property
    def state(self) -> DurableState:
        return self._state

    @property
    def stopped(self) -> bool:
        """The platform said this device is revoked, or knows more of its log than it does."""
        return self._state.load("stopped") is not None

    def record(
        self,
        kind: str,
        payload: Payload,
        *,
        idempotency_key: str | None = None,
        occurred_at_ms: int | None = None,
    ) -> DeviceEvent:
        """Store one event durably and return it. Raises PowerLostError if that is not certain.

        After a power loss, call again with the same key: the event is written once.
        """
        if PAYLOADS.get(kind) is not type(payload):
            raise WrongReporterError(f"the payload does not belong to {kind}")
        if isinstance(payload, Movement) and not self._speaks_for_a_side(payload):
            raise WrongReporterError("this device speaks for neither holder")
        return self.record_unchecked(
            kind,
            payload.to_wire(),
            idempotency_key=idempotency_key,
            occurred_at_ms=occurred_at_ms,
        )

    def record_unchecked(
        self,
        kind: str,
        payload: JsonObject,
        *,
        idempotency_key: str | None = None,
        occurred_at_ms: int | None = None,
    ) -> DeviceEvent:
        """Store and sign anything, as a faulty release would."""
        self.flash.require_power()
        if self.stopped:
            raise WrongReporterError("this device was told to stop")
        return self._log.append(
            kind,
            payload,
            self.clock.now_ms() if occurred_at_ms is None else occurred_at_ms,
            idempotency_key or self.new_id(),
        )

    def world_now_ms(self) -> int:
        """True time, for physics such as a draining battery. Never written into an event."""
        return self._world.now_ms()

    def new_id(self) -> str:
        return self._entropy.uuid()

    def accept_grants(self, batch: GrantBatch) -> int:
        self.flash.require_power()
        return self._vault.accept(batch)

    def use_code(self, grant_id: str, entry: CodeEntry) -> CodeResult:
        """Check a code for a parcel already identified, and record the hand-off it proves."""
        self.flash.require_power()
        grant = self._vault.find(grant_id)
        if grant is None:
            raise MessageRefusedError("no such grant is armed on this device")
        verification = self._vault.check(grant, entry)
        if verification.outcome != "ACCEPTED":
            rejected = CodeRejected(reason=verification.outcome, grant_id=grant_id)
            return CodeResult(verification.outcome, self.record("CODE_REJECTED", rejected))
        return CodeResult("ACCEPTED", self.record_grant_use(grant))

    def record_grant_use(self, grant: GrantRecord) -> DeviceEvent:
        movement = Movement(
            parcel_id=grant.parcel_id,
            leg_id=grant.leg_id,
            from_holder=grant.from_holder,
            to_holder=grant.to_holder,
            handover_id=grant.handover_id,
            grant_id=grant.grant_id,
        )
        return self.record(MOVEMENT_OF_PURPOSE[grant.purpose], movement)

    def batches(self, size: int = DEFAULT_BATCH_SIZE) -> Sequence[EventBatch]:
        """Every event the server has not acknowledged, oldest first."""
        waiting = self._log.unacknowledged()
        return tuple(
            EventBatch(
                batch_id=self.new_id(),
                device_id=self.device_id,
                sent_at_ms=self.clock.now_ms(),
                events=tuple(waiting[start : start + size]),
            )
            for start in range(0, len(waiting), size)
        )

    def sync(self, link: SyncLink, batch_size: int = DEFAULT_BATCH_SIZE) -> bool:
        """Send what is waiting. True when the server now holds everything.

        A missing answer does not stop the batches behind it; the next sync starts again after
        the last acknowledged sequence.
        """
        self.flash.require_power()
        for batch in self.batches(batch_size):
            if self.stopped:
                break
            try:
                ack = link.exchange(batch)
            except LinkUnreachableError:
                break
            except NoAnswerError:
                continue
            if ack.device_status == "REVOKED" and not self.ignores_revocation:
                self._stop("REVOKED")
            elif ack.acknowledged_through > self._log.last_sequence:
                self._stop("SERVER_KNOWS_MORE")
            else:
                self._log.acknowledge(ack.acknowledged_through)
        return not self._log.unacknowledged()

    def reboot(self) -> None:
        """Power returns. Only what reached flash is still known."""
        self.flash.restore_power()
        self._load()

    def twin(self, entropy: SeededEntropy) -> "SimulatedDevice":
        """A second device with the same key and a copy of the same storage."""
        return SimulatedDevice(
            self.identity, self._pairing, self._world, entropy, Flash(self.flash.content)
        )

    def _load(self) -> None:
        journal = Journal(self.flash)
        self._state = DurableState(journal)
        self._log = EventLog(self.device_id, self._pairing.signing_key, journal, self._state)
        self._vault = GrantVault(
            self.device_id,
            self._pairing.platform_key,
            self._pairing.verifier_key,
            self._state,
            self.clock,
            self._pairing.keypad_limit,
        )

    def _speaks_for_a_side(self, payload: Movement) -> bool:
        me = self.identity.to_rule()
        return any(
            me.speaks_for(holder.to_rule()) for holder in (payload.from_holder, payload.to_holder)
        )

    def _stop(self, reason: str) -> None:
        self._vault.disarm()
        self._state.save("stopped", {"reason": reason})
