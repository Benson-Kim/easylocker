"""What the platform sends to a device, and what the device answers."""

from dataclasses import dataclass, replace
from typing import Any, Literal

from device_sim.encoding import JsonObject
from device_sim.payloads import HolderRef
from device_sim.signing import PublicKey, SigningKey
from easylocker_rules import ArmedGrant, GrantTerms
from easylocker_rules.custody import GrantPurpose

GRANT_BATCH_DOMAIN = "easylocker/grant-batch/v1"
COMMAND_DOMAIN = "easylocker/device-command/v1"
REPLY_DOMAIN = "easylocker/command-reply/v1"

CommandAction = Literal["UNLOCK", "REPORT_DOOR"]
UnlockReason = Literal["paid_release", "phone_unlock", "service", "override"]
ReplyOutcome = Literal["ACKED", "FAILED", "UNKNOWN", "REFUSED", "REPEATED", "DOOR_REPORT"]
ReplyReason = Literal[
    "LOCK_DID_NOT_MOVE",
    "DOOR_NOT_SEEN_OPEN",
    "BAD_SIGNATURE",
    "WRONG_DEVICE",
    "EXPIRED",
    "UNKNOWN_COMPARTMENT",
    "RATE_CAPPED",
    "INTERRUPTED",
]
DoorReading = Literal["OPEN", "CLOSED"]


@dataclass(frozen=True)
class GrantRecord:
    """A code's verifier and the hand-off it allows. The code itself is never here."""

    grant_id: str
    verifier: str
    purpose: GrantPurpose
    not_before_ms: int
    expires_at_ms: int
    attempt_limit: int
    parcel_id: str
    leg_id: str | None
    handover_id: str
    from_holder: HolderRef
    to_holder: HolderRef
    compartment_id: str | None = None

    def to_rule(self) -> ArmedGrant:
        terms = GrantTerms(
            self.grant_id, self.not_before_ms, self.expires_at_ms, self.attempt_limit
        )
        return ArmedGrant(terms, self.verifier)

    def to_wire(self) -> dict[str, Any]:
        return {
            **self.__dict__,
            "from_holder": self.from_holder.to_wire(),
            "to_holder": self.to_holder.to_wire(),
        }

    @classmethod
    def from_wire(cls, data: JsonObject) -> "GrantRecord":
        holders = {
            name: HolderRef.model_validate(data[name]) for name in ("from_holder", "to_holder")
        }
        return cls(**{**data, **holders})


@dataclass(frozen=True)
class GrantBatch:
    device_id: str
    batch_sequence: int
    arm: tuple[GrantRecord, ...]
    revoke: tuple[str, ...]
    signature: str = ""

    def body(self) -> dict[str, Any]:
        return {
            "device_id": self.device_id,
            "batch_sequence": self.batch_sequence,
            "arm": [grant.to_wire() for grant in self.arm],
            "revoke": list(self.revoke),
        }

    def signed_with(self, key: SigningKey) -> "GrantBatch":
        return replace(self, signature=key.sign(GRANT_BATCH_DOMAIN, self.body()))

    def is_signed_by(self, key: PublicKey) -> bool:
        return key.accepts(GRANT_BATCH_DOMAIN, self.body(), self.signature)

    def to_wire(self) -> dict[str, Any]:
        return {**self.body(), "signature": self.signature}


@dataclass(frozen=True)
class DeviceCommand:
    """Names one compartment. There is no form that opens several."""

    command_id: str
    device_id: str
    action: CommandAction
    compartment_id: str
    reason: UnlockReason | None
    nonce: str
    issued_at_ms: int
    expires_at_ms: int
    signature: str = ""

    def body(self) -> dict[str, Any]:
        return {name: value for name, value in self.__dict__.items() if name != "signature"}

    def signed_with(self, key: SigningKey) -> "DeviceCommand":
        return replace(self, signature=key.sign(COMMAND_DOMAIN, self.body()))

    def is_signed_by(self, key: PublicKey) -> bool:
        return key.accepts(COMMAND_DOMAIN, self.body(), self.signature)

    def to_wire(self) -> dict[str, Any]:
        return {**self.body(), "signature": self.signature}


@dataclass(frozen=True)
class CommandReply:
    """`first_outcome` is set only on `REPEATED` and says how the first delivery ended.

    `FAILED` means the lock did not move. Whenever the door may be open the outcome is `UNKNOWN`,
    and the door's state decides.
    """

    command_id: str
    device_id: str
    outcome: ReplyOutcome
    reason: ReplyReason | None
    first_outcome: ReplyOutcome | None
    door: DoorReading | None
    answered_at_ms: int
    signature: str = ""

    def body(self) -> dict[str, Any]:
        return {name: value for name, value in self.__dict__.items() if name != "signature"}

    def signed_with(self, key: SigningKey) -> "CommandReply":
        return replace(self, signature=key.sign(REPLY_DOMAIN, self.body()))

    def is_signed_by(self, key: PublicKey) -> bool:
        return key.accepts(REPLY_DOMAIN, self.body(), self.signature)

    def to_wire(self) -> dict[str, Any]:
        return {**self.body(), "signature": self.signature}
