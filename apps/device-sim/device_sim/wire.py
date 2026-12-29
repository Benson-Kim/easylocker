import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from functools import cached_property
from types import MappingProxyType
from typing import Any, ClassVar, Literal

from device_sim.encoding import LARGEST_INTEGER, JsonObject, canonical_json
from device_sim.envelope import FORMAT_VERSION, SignedMessage
from device_sim.errors import NotCanonicalError, UnreadableMessageError
from device_sim.signing import ALGORITHMS, SIGNATURE_TEXT

GENESIS_HASH = "0" * 64

DeviceStanding = Literal["REGISTERED", "ACTIVE", "SUSPENDED", "REVOKED"]


def _whole(value: object, least: int) -> bool:
    return type(value) is int and least <= value <= LARGEST_INTEGER


def _matching(pattern: str) -> Callable[[object], bool]:
    compiled = re.compile(pattern)
    return lambda value: isinstance(value, str) and compiled.fullmatch(value) is not None


def _short_text(value: object) -> bool:
    return isinstance(value, str) and 0 < len(value) <= 200


_EVENT_FIELDS: Mapping[str, Callable[[object], bool]] = MappingProxyType(
    {
        "v": lambda value: _whole(value, FORMAT_VERSION) and value == FORMAT_VERSION,
        "alg": lambda value: value in ALGORITHMS,
        "key_id": _matching(r"[0-9a-f]{32}"),
        "device_id": _short_text,
        "sequence": lambda value: _whole(value, 1),
        "kind": _matching(r"[A-Z][A-Z_]{0,63}"),
        "payload": lambda value: isinstance(value, Mapping),
        "occurred_at_ms": lambda value: _whole(value, 0),
        "idempotency_key": _short_text,
        "prev_hash": _matching(r"[0-9a-f]{64}"),
        "signature": _matching(SIGNATURE_TEXT.pattern),
    }
)


@dataclass(frozen=True)
class DeviceEvent(SignedMessage):
    DOMAIN: ClassVar[str] = "easylocker/device-event/v1"

    device_id: str
    sequence: int
    kind: str
    payload: JsonObject
    occurred_at_ms: int
    idempotency_key: str
    prev_hash: str

    @cached_property
    def hash(self) -> str:
        return self.message_hash()

    @classmethod
    def read(cls, data: object) -> "DeviceEvent":
        """Read an event someone else sent. Raises UnreadableMessageError unless it is exact."""
        if not isinstance(data, Mapping) or data.keys() != _EVENT_FIELDS.keys():
            raise UnreadableMessageError("an event has exactly the fields its format names")
        wrong = [name for name, fits in _EVENT_FIELDS.items() if not fits(data[name])]
        if wrong:
            raise UnreadableMessageError(f"unusable fields: {', '.join(wrong)}")
        try:
            canonical_json(data)
        except NotCanonicalError as error:
            raise UnreadableMessageError("the event has no canonical form") from error
        return cls(**data)

    @classmethod
    def from_wire(cls, data: JsonObject) -> "DeviceEvent":
        """Read back what this side wrote, right or wrong."""
        return cls(**data)


@dataclass(frozen=True)
class EventBatch:
    batch_id: str
    device_id: str
    sent_at_ms: int
    events: tuple[DeviceEvent, ...]
    positions: tuple[JsonObject, ...] = ()
    """Where the device was at events that hold only a hash of it."""

    def to_wire(self) -> dict[str, Any]:
        beside = {"positions": [dict(item) for item in self.positions]} if self.positions else {}
        return {
            **beside,
            "batch_id": self.batch_id,
            "device_id": self.device_id,
            "sent_at_ms": self.sent_at_ms,
            "events": [event.to_wire() for event in self.events],
        }

    @classmethod
    def from_wire(cls, data: JsonObject) -> "EventBatch":
        events = tuple(DeviceEvent.from_wire(event) for event in data["events"])
        positions = tuple(data.get("positions", ()))
        return cls(**{**data, "events": events, "positions": positions})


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
