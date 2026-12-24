from dataclasses import dataclass
from typing import Any

from device_sim.clock import MINUTE_MS, Clock
from device_sim.journal import DurableState
from device_sim.messages import CommandReply, DeviceCommand, ReplyOutcome, ReplyReason
from device_sim.signing import PublicKey

_GATE = "command_gate"


@dataclass(frozen=True)
class CommandRate:
    max_commands: int = 6
    window_ms: int = MINUTE_MS


@dataclass(frozen=True)
class Refusal:
    outcome: ReplyOutcome
    reason: ReplyReason | None = None
    first_outcome: ReplyOutcome | None = None
    starts_flood: bool = False


class CommandGate:
    """Decides whether a command may act, and remembers every one that did."""

    def __init__(
        self,
        device_id: str,
        platform_key: PublicKey,
        state: DurableState,
        clock: Clock,
        rate: CommandRate,
    ) -> None:
        self._device_id = device_id
        self._platform_key = platform_key
        self._state = state
        self._clock = clock
        self._rate = rate

    def admit(self, command: DeviceCommand, compartment_exists: bool) -> Refusal | None:
        """None means act now. The nonce is already stored, so a repeat can never act again."""
        if not command.is_signed_by(self._platform_key):
            return Refusal("REFUSED", "BAD_SIGNATURE")
        if command.device_id != self._device_id:
            return Refusal("REFUSED", "WRONG_DEVICE")
        memory = self._memory()
        seen = memory["nonces"].get(command.nonce)
        if seen is not None:
            return Refusal("REPEATED", seen["reason"], seen["outcome"])
        now_ms = max(self._clock.now_ms(), memory["last_seen_ms"])
        if now_ms >= command.expires_at_ms:
            return Refusal("REFUSED", "EXPIRED")
        if not compartment_exists:
            return Refusal("REFUSED", "UNKNOWN_COMPARTMENT")
        recent = [at_ms for at_ms in memory["recent_ms"] if now_ms - at_ms < self._rate.window_ms]
        flooded = len(recent) >= self._rate.max_commands
        nonces = memory["nonces"]
        if not flooded:
            recent.append(now_ms)
            nonces = {**nonces, command.nonce: {"outcome": "FAILED", "reason": "INTERRUPTED"}}
        self._state.save(
            _GATE,
            {
                "nonces": nonces,
                "recent_ms": recent,
                "last_seen_ms": now_ms,
                "flooded": flooded,
            },
        )
        if flooded:
            return Refusal("REFUSED", "RATE_CAPPED", starts_flood=not memory["flooded"])
        return None

    def settle(self, command: DeviceCommand, reply: CommandReply) -> None:
        memory = self._memory()
        ended = {"outcome": reply.outcome, "reason": reply.reason}
        self._state.save(_GATE, {**memory, "nonces": {**memory["nonces"], command.nonce: ended}})

    def _memory(self) -> dict[str, Any]:
        return self._state.load(_GATE) or {
            "nonces": {},
            "recent_ms": [],
            "last_seen_ms": 0,
            "flooded": False,
        }
