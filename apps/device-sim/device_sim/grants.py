from collections.abc import Sequence
from types import MappingProxyType
from typing import Any

from device_sim.clock import Clock
from device_sim.errors import MessageRefusedError
from device_sim.journal import DurableState
from device_sim.messages import GrantBatch, GrantRecord
from device_sim.signing import PublicKey
from easylocker_rules import (
    CodeEntry,
    GrantUse,
    HandoverCodeChecker,
    KeypadLimit,
    KeypadVerification,
    Verification,
    VerifierState,
)

_CODES = "codes"
_GRANTS = "grants"


class _DurableVerifierState:
    def __init__(self, state: DurableState) -> None:
        self._state = state

    def load(self) -> VerifierState | None:
        stored = self._state.load(_CODES)
        if stored is None:
            return None
        uses = {grant_id: GrantUse(**use) for grant_id, use in stored["uses"].items()}
        return VerifierState(**{**stored, "uses": MappingProxyType(uses)})

    def save(self, state: VerifierState) -> None:
        self._state.save(
            _CODES,
            {
                "last_seen_ms": state.last_seen_ms,
                "keypad_misses": state.keypad_misses,
                "keypad_locked_until_ms": state.keypad_locked_until_ms,
                "uses": {
                    grant_id: {"failed_attempts": use.failed_attempts, "used": use.used}
                    for grant_id, use in state.uses.items()
                },
            },
        )


class GrantVault:
    """Verifiers pushed by the platform, checked with the shared rule."""

    def __init__(
        self,
        device_id: str,
        platform_key: PublicKey,
        verifier_key: bytes,
        state: DurableState,
        clock: Clock,
        keypad_limit: KeypadLimit,
    ) -> None:
        self._device_id = device_id
        self._platform_key = platform_key
        self._state = state
        self._checker = HandoverCodeChecker(
            verifier_key, _DurableVerifierState(state), clock.now_ms, keypad_limit
        )

    def accept(self, batch: GrantBatch) -> int:
        """Store the batch and return the highest batch sequence held. A repeat changes nothing."""
        if batch.device_id != self._device_id or not batch.is_signed_by(self._platform_key):
            raise MessageRefusedError("the grant batch is not for this device or not genuine")
        held = self._held()
        if batch.batch_sequence <= held["batch_sequence"]:
            return int(held["batch_sequence"])
        if batch.batch_sequence != held["batch_sequence"] + 1:
            raise MessageRefusedError("an earlier grant batch is missing")
        armed = {**held["armed"], **{grant.grant_id: grant.to_wire() for grant in batch.arm}}
        for grant_id in batch.revoke:
            armed.pop(grant_id, None)
        self._state.save(_GRANTS, {"batch_sequence": batch.batch_sequence, "armed": armed})
        return batch.batch_sequence

    def disarm(self) -> None:
        self._state.save(_GRANTS, {**self._held(), "armed": {}})

    def armed(self) -> Sequence[GrantRecord]:
        return tuple(GrantRecord.from_wire(grant) for grant in self._held()["armed"].values())

    def find(self, grant_id: str) -> GrantRecord | None:
        return next((grant for grant in self.armed() if grant.grant_id == grant_id), None)

    def check(self, grant: GrantRecord, entry: CodeEntry) -> Verification:
        return self._checker.check(grant.to_rule(), entry)

    def check_keypad(self, entry: CodeEntry) -> KeypadVerification:
        return self._checker.check_keypad([grant.to_rule() for grant in self.armed()], entry)

    def _held(self) -> dict[str, Any]:
        return self._state.load(_GRANTS) or {"batch_sequence": 0, "armed": {}}
