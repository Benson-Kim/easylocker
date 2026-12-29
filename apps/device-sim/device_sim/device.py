from collections.abc import Mapping, Sequence
from contextlib import AbstractContextManager
from dataclasses import asdict, dataclass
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
from device_sim.payloads import (
    PAYLOADS,
    CodeRejected,
    HandOver,
    Movement,
    Payload,
    Position,
    TakenBy,
)
from device_sim.requests import Purpose, SyncRequest, request_body, request_message
from device_sim.signing import PublicKey, SigningKey
from device_sim.transport import SyncLink
from device_sim.wire import BatchAck, DeviceEvent, DeviceStanding, EventBatch
from easylocker_rules import CodeEntry, Device, KeypadLimit, SaltedPosition, position_hash
from easylocker_rules.custody import GrantPurpose
from easylocker_rules.handover_code import VerifyOutcome

DeviceKind = Literal["field_phone", "desk", "locker_controller", "operations"]

StopReason = Literal["REVOKED", "SERVER_KNOWS_MORE", "SERVER_HOLDS_ANOTHER_EVENT", "LOG_DAMAGED"]

DEFAULT_KEYPAD_LIMIT = KeypadLimit(max_misses=5, lockout_ms=MINUTE_MS)
DEFAULT_BATCH_SIZE = 50
_BESIDE = "positions"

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
        self.ignored_revocations = 0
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
        return self.stop_reason is not None

    @property
    def stop_reason(self) -> StopReason | None:
        """Why this device records and sends nothing more. Its log stays for review."""
        if self._journal.damaged:
            return "LOG_DAMAGED"
        stored = self._state.load("stopped")
        return None if stored is None else stored["reason"]

    def one_record(self) -> AbstractContextManager[None]:
        """Whatever is stored inside survives a power cut together or not at all."""
        return self._journal.one_record()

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

    def keep_beside(self, position: Position) -> str:
        """Returns the hash that an event signs. The position waits here for the batch."""
        salted = SaltedPosition(**position.to_wire(), salt=self._entropy.bytes(16).hex())
        proof = position_hash(salted)
        self._state.save(_BESIDE, {**(self._state.load(_BESIDE) or {}), proof: asdict(salted)})
        return proof

    def beside(self, events: Sequence[DeviceEvent]) -> tuple[JsonObject, ...]:
        kept = self._state.load(_BESIDE) or {}
        signed = [
            holder.get("position_hash")
            for event in events
            for holder in (event.payload, event.payload.get("visit") or {})
        ]
        return tuple(kept[proof] for proof in signed if proof in kept)

    def world_now_ms(self) -> int:
        """True time, for physics such as a draining battery. Never written into an event."""
        return self._world.now_ms()

    def new_id(self) -> str:
        return self._entropy.uuid()

    def accept_grants(self, batch: GrantBatch) -> int:
        self.flash.require_power()
        return self._vault.accept(batch)

    def use_code(
        self, grant_id: str, entry: CodeEntry, taken_by: TakenBy | None = None
    ) -> CodeResult:
        """Check a code for a parcel already identified, and record the hand-off it proves."""
        self.flash.require_power()
        grant = self._vault.find(grant_id)
        if grant is None:
            raise MessageRefusedError("no such grant is armed on this device")
        if self.stopped:
            raise WrongReporterError("this device was told to stop")
        with self.one_record():
            verification = self._vault.check(grant, entry)
            if verification.outcome != "ACCEPTED":
                rejected = CodeRejected(reason=verification.outcome, grant_id=grant_id)
                return CodeResult(verification.outcome, self.record("CODE_REJECTED", rejected))
            return CodeResult("ACCEPTED", self.record_grant_use(grant, taken_by))

    def record_grant_use(self, grant: GrantRecord, taken_by: TakenBy | None = None) -> DeviceEvent:
        movement = Movement(
            parcel_id=grant.parcel_id,
            leg_id=grant.leg_id,
            from_holder=grant.from_holder,
            to_holder=grant.to_holder,
            handover_id=grant.handover_id,
            grant_id=grant.grant_id,
        )
        kind = MOVEMENT_OF_PURPOSE[grant.purpose]
        if kind != "HANDOVER":
            return self.record(kind, movement)
        return self.record(kind, HandOver(**dict(movement), taken_by=taken_by))

    def sign_request(self, purpose: Purpose, body: bytes) -> str:
        """For the Device-Signature header. The body must then be sent byte for byte."""
        return self.signing_key.sign(request_message(purpose, body))

    def sign_batch(self, batch: EventBatch) -> SyncRequest:
        return SyncRequest(batch, self.sign_request("sync", request_body(batch.to_wire())))

    def batches(self, size: int = DEFAULT_BATCH_SIZE) -> Sequence[EventBatch]:
        """Every event the server has not acknowledged, oldest first."""
        waiting = self._log.unacknowledged()
        return tuple(
            EventBatch(
                batch_id=self.new_id(),
                device_id=self.device_id,
                sent_at_ms=self.clock.now_ms(),
                events=tuple(waiting[start : start + size]),
                positions=self.beside(waiting[start : start + size]),
            )
            for start in range(0, len(waiting), size)
        )

    def sync(self, link: SyncLink, batch_size: int = DEFAULT_BATCH_SIZE) -> bool:
        """Send what is waiting. True when the server now holds everything.

        A missing answer does not stop the batches behind it, but nothing after it counts as
        acknowledged: a conflict may have been in the answer that was lost. The next sync starts
        again at the first event whose own batch was not answered.
        """
        self.flash.require_power()
        every_answer_came = True
        for batch in self.batches(batch_size):
            if self.stopped:
                break
            try:
                ack = link.exchange(self.sign_batch(batch))
            except LinkUnreachableError:
                break
            except NoAnswerError:
                every_answer_came = False
                continue
            reason = self._reason_to_stop(ack)
            if reason is not None:
                self._stop(reason)
            elif every_answer_came:
                self._log.acknowledge(min(ack.acknowledged_through, batch.events[-1].sequence))
        return not self._log.unacknowledged()

    def _reason_to_stop(self, ack: BatchAck) -> StopReason | None:
        if ack.device_status == "REVOKED":
            if not self.ignores_revocation:
                return "REVOKED"
            self.ignored_revocations += 1
        if ack.conflict_at is not None:
            return "SERVER_HOLDS_ANOTHER_EVENT"
        if ack.acknowledged_through > self._log.last_sequence:
            return "SERVER_KNOWS_MORE"
        return None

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
        journal = self._journal = Journal(self.flash)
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

    def _stop(self, reason: StopReason) -> None:
        with self.one_record():
            self._vault.disarm()
            self._state.save("stopped", {"reason": reason})
