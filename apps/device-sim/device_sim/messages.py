"""What the platform sends to a device, and what the device answers."""

from dataclasses import dataclass
from typing import Any, ClassVar, Literal

from device_sim.encoding import JsonObject
from device_sim.envelope import SignedMessage
from device_sim.payloads import HolderRef
from easylocker_rules import ArmedGrant, GrantTerms
from easylocker_rules.custody import GrantPurpose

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
class GrantBatch(SignedMessage):
    DOMAIN: ClassVar[str] = "easylocker/grant-batch/v1"

    device_id: str
    batch_sequence: int
    arm: tuple[GrantRecord, ...]
    revoke: tuple[str, ...]

    def _content(self) -> dict[str, Any]:
        return {
            "device_id": self.device_id,
            "batch_sequence": self.batch_sequence,
            "arm": [grant.to_wire() for grant in self.arm],
            "revoke": list(self.revoke),
        }


@dataclass(frozen=True)
class DeviceCommand(SignedMessage):
    """Names one compartment. There is no form that opens several."""

    DOMAIN: ClassVar[str] = "easylocker/device-command/v1"

    command_id: str
    device_id: str
    action: CommandAction
    compartment_id: str
    reason: UnlockReason | None
    nonce: str
    issued_at_ms: int
    expires_at_ms: int


@dataclass(frozen=True)
class CommandReply(SignedMessage):
    """`first_outcome` is set only on `REPEATED` and says how the first delivery ended.

    `FAILED` means the lock did not move. Whenever the door may be open the outcome is `UNKNOWN`,
    and the door's state decides.
    """

    DOMAIN: ClassVar[str] = "easylocker/command-reply/v1"

    command_id: str
    device_id: str
    outcome: ReplyOutcome
    reason: ReplyReason | None
    first_outcome: ReplyOutcome | None
    door: DoorReading | None
    answered_at_ms: int
