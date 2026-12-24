from collections.abc import Sequence

from device_sim.clock import MINUTE_MS, Clock
from device_sim.entropy import SeededEntropy
from device_sim.messages import (
    CommandAction,
    DeviceCommand,
    GrantBatch,
    GrantRecord,
    UnlockReason,
)
from device_sim.payloads import HolderRef
from device_sim.signing import SigningKey
from easylocker_rules import CodeEntry, GrantTerms, make_verifier
from easylocker_rules.custody import GrantPurpose

DEFAULT_COMMAND_TTL_MS = 2 * MINUTE_MS
DEFAULT_ATTEMPT_LIMIT = 5


class PlatformDesk:
    """The platform's side of one device: its own signing key for it, grants and commands."""

    def __init__(self, device_id: str, clock: Clock, entropy: SeededEntropy) -> None:
        self.device_id = device_id
        self.signing_key = SigningKey.generate(entropy.child("platform-key"))
        self.verifier_key = entropy.child("verifier-key").bytes(32)
        self._clock = clock
        self._entropy = entropy.child("messages")
        self._batch_sequence = 0

    def grant(
        self,
        *,
        grant_id: str,
        entry: CodeEntry,
        purpose: GrantPurpose,
        valid_from_ms: int,
        expires_at_ms: int,
        parcel_id: str,
        leg_id: str | None,
        handover_id: str,
        from_holder: HolderRef,
        to_holder: HolderRef,
        compartment_id: str | None = None,
        attempt_limit: int = DEFAULT_ATTEMPT_LIMIT,
    ) -> GrantRecord:
        terms = GrantTerms(grant_id, valid_from_ms, expires_at_ms, attempt_limit)
        return GrantRecord(
            grant_id=grant_id,
            verifier=make_verifier(self.verifier_key, terms, entry),
            purpose=purpose,
            not_before_ms=valid_from_ms,
            expires_at_ms=expires_at_ms,
            attempt_limit=attempt_limit,
            parcel_id=parcel_id,
            leg_id=leg_id,
            handover_id=handover_id,
            from_holder=from_holder,
            to_holder=to_holder,
            compartment_id=compartment_id,
        )

    def grant_batch(
        self, arm: Sequence[GrantRecord] = (), revoke: Sequence[str] = ()
    ) -> GrantBatch:
        self._batch_sequence += 1
        return GrantBatch(
            self.device_id, self._batch_sequence, tuple(arm), tuple(revoke)
        ).signed_with(self.signing_key)

    def unlock(
        self,
        compartment_id: str,
        reason: UnlockReason = "paid_release",
        ttl_ms: int = DEFAULT_COMMAND_TTL_MS,
    ) -> DeviceCommand:
        return self._command("UNLOCK", compartment_id, reason, ttl_ms)

    def ask_door(self, compartment_id: str) -> DeviceCommand:
        return self._command("REPORT_DOOR", compartment_id, None, DEFAULT_COMMAND_TTL_MS)

    def _command(
        self,
        action: CommandAction,
        compartment_id: str,
        reason: UnlockReason | None,
        ttl_ms: int,
    ) -> DeviceCommand:
        now_ms = self._clock.now_ms()
        return DeviceCommand(
            command_id=self._entropy.uuid(),
            device_id=self.device_id,
            action=action,
            compartment_id=compartment_id,
            reason=reason,
            nonce=self._entropy.bytes(16).hex(),
            issued_at_ms=now_ms,
            expires_at_ms=now_ms + ttl_ms,
        ).signed_with(self.signing_key)
