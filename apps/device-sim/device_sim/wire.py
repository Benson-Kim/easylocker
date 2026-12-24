from dataclasses import dataclass, replace
from functools import cached_property
from typing import Any, Literal

from device_sim.encoding import JsonObject, digest
from device_sim.signing import PublicKey, SigningKey

EVENT_DOMAIN = "easylocker/device-event/v1"
GENESIS_HASH = "0" * 64

DeviceStanding = Literal["REGISTERED", "ACTIVE", "SUSPENDED", "REVOKED"]


@dataclass(frozen=True)
class DeviceEvent:
    device_id: str
    sequence: int
    kind: str
    payload: JsonObject
    occurred_at_ms: int
    idempotency_key: str
    prev_hash: str
    signature: str = ""

    def body(self) -> dict[str, Any]:
        """Everything the signature and the hash cover."""
        return {
            "device_id": self.device_id,
            "sequence": self.sequence,
            "kind": self.kind,
            "payload": self.payload,
            "occurred_at_ms": self.occurred_at_ms,
            "idempotency_key": self.idempotency_key,
            "prev_hash": self.prev_hash,
        }

    @cached_property
    def hash(self) -> str:
        """Leaves the signature out, so signing the same event twice cannot fork the chain."""
        return digest(EVENT_DOMAIN, self.body())

    def signed_with(self, key: SigningKey) -> "DeviceEvent":
        return replace(self, signature=key.sign(EVENT_DOMAIN, self.body()))

    def is_signed_by(self, key: PublicKey) -> bool:
        return key.accepts(EVENT_DOMAIN, self.body(), self.signature)

    def to_wire(self) -> dict[str, Any]:
        return {**self.body(), "signature": self.signature}

    @classmethod
    def from_wire(cls, data: JsonObject) -> "DeviceEvent":
        return cls(**data)


@dataclass(frozen=True)
class EventBatch:
    batch_id: str
    device_id: str
    sent_at_ms: int
    events: tuple[DeviceEvent, ...]

    def to_wire(self) -> dict[str, Any]:
        return {
            "batch_id": self.batch_id,
            "device_id": self.device_id,
            "sent_at_ms": self.sent_at_ms,
            "events": [event.to_wire() for event in self.events],
        }

    @classmethod
    def from_wire(cls, data: JsonObject) -> "EventBatch":
        events = tuple(DeviceEvent.from_wire(event) for event in data["events"])
        return cls(**{**data, "events": events})


@dataclass(frozen=True)
class BatchAck:
    """`acknowledged_through` is the highest sequence up to which the server holds every event.

    `conflict_at` is the lowest sequence in this batch at which the server holds a different
    event, so the one that was sent is not kept under that number.
    """

    batch_id: str
    device_id: str
    acknowledged_through: int
    conflict_at: int | None
    device_status: DeviceStanding

    def to_wire(self) -> dict[str, Any]:
        return dict(self.__dict__)
