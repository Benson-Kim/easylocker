"""One device's log as the server keeps it: which number an entry takes, and what is held."""

import json
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from typing import Any
from uuid import UUID, uuid4

from app.features.custody.domain.payloads import read_payload
from app.features.custody.domain.positions import (
    NONE_BESIDE,
    Ambiguous,
    KeptPosition,
    PositionsBeside,
    put_back,
    take_apart,
)
from easylocker_rules import SignedEvent, read_event
from easylocker_rules.custody import DeviceStatus

LARGEST_NUMBER = 2**53 - 1
FARTHEST_AHEAD = 10_000
"""An honest log has no holes, so a number far past the last one held is a mistake or an attack.
Holding it would move the revocation point there."""

EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)
_LAST_MOMENT_MS = (datetime(9999, 1, 1, tzinfo=timezone.utc) - EPOCH) // timedelta(milliseconds=1)


def to_ms(moment: datetime) -> int:
    return (moment - EPOCH) // timedelta(milliseconds=1)


def from_ms(value: int) -> datetime:
    return EPOCH + timedelta(milliseconds=value)


REPEATED = "?repeated"
"""No event has a field of this name, so what is stored reads as unusable again."""


@dataclass(frozen=True)
class Entry:
    """One entry of a batch. `event` is None when it is not an event of this format.

    raw is what was sent without any exact position, and what is stored. position is kept beside
    it, for as long as positions are kept. The hashes are those of what was sent."""

    raw: bytes
    raw_hash: bytes
    event: SignedEvent | None
    event_hash: bytes
    claimed_device: Any
    claimed_number: Any
    position: KeptPosition | None = field(default=None, repr=False)

    @classmethod
    def of(cls, sent: Any, beside: PositionsBeside = NONE_BESIDE) -> "Entry":
        event, raw_hash = read_event(sent), sha256(_as_json(sent)).digest()
        position = KeptPosition.of(event.payload, beside) if event and _is_known(event) else None
        return cls(
            _as_json(take_apart(sent, position)),
            raw_hash,
            event,
            _hash_of(event) or raw_hash,
            *_claims(sent),
            position,
        )

    @classmethod
    def stored(cls, raw: bytes, event_hash: bytes, position: KeptPosition | None) -> "Entry":
        """Once its position is deleted, an event of an earlier release reads as one without."""
        sent = put_back(json.loads(raw), position)
        return cls(raw, event_hash, read_event(sent), event_hash, *_claims(sent), position)

    @property
    def payload(self) -> dict[str, Any] | None:
        """As it is stored, so without an exact position."""
        return json.loads(self.raw)["payload"] if self.event else None

    @property
    def occurred_at(self) -> datetime | None:
        """None for a time no calendar has. The entry itself still says what was sent."""
        if self.event is None or self.event.occurred_at_ms >= _LAST_MOMENT_MS:
            return None
        return from_ms(self.event.occurred_at_ms)

    def own_number(self, device_id: UUID) -> int | None:
        number = self.claimed_number
        claims = self.claimed_device == str(device_id) and type(number) is int
        return number if claims and 1 <= number <= LARGEST_NUMBER else None


def _is_known(event: SignedEvent) -> bool:
    return read_payload(event.kind, event.payload, event.occurred_at_ms) is not None


def _hash_of(event: SignedEvent | None) -> bytes | None:
    """Leaves the signature out where it can, so signing twice does not look like a clash."""
    return bytes.fromhex(event.hash) if event else None


def _claims(sent: Any) -> tuple[Any, Any]:
    fields = sent if isinstance(sent, dict) else {}
    return fields.get("device_id"), fields.get("sequence")


def _as_json(value: Any) -> bytes:
    return json.dumps(value, separators=(",", ":"), default=_as_pairs).encode()


def _as_pairs(value: Any) -> Any:
    if isinstance(value, Ambiguous):
        return {REPEATED: [list(pair) for pair in value.pairs]}
    raise TypeError("only JSON is stored")


@dataclass(frozen=True)
class Held:
    """What of a device's log matters to a batch: the numbers it names, the ones just before them,
    and all those behind a gap."""

    acknowledged_through: int
    hashes: Mapping[int, bytes]
    unreadable: Collection[int]
    ahead: Collection[int]

    def contiguous_through(self) -> int:
        number = self.acknowledged_through
        while number + 1 in self.ahead:
            number += 1
        return number


def assign_numbers(device_id: UUID, entries: Sequence[Entry], held: Held) -> list[int | None]:
    """The number each entry takes in this device's log.

    An entry without a number of this device's own fills the hole that the device's own numbering
    leaves for it, so it cannot hold up the events behind it. Without a hole it takes none: a
    number given to it could be the device's next honest one.
    """
    kept = {event_hash: number for number, event_hash in held.hashes.items()}
    numbers = [entry.own_number(device_id) or kept.get(entry.event_hash) for entry in entries]
    below = held.acknowledged_through
    waiting = sorted(held.ahead)
    for place, number in enumerate(numbers):
        if number is None:
            later = [n for n in (*numbers[place + 1 :], *waiting) if n and n > below]
            if later and min(later) > below + 1:
                number = numbers[place] = below + 1
        below = number or below
    return numbers


@dataclass(frozen=True)
class StoredEvent:
    """An event as it was received, with the device's standing at that moment."""

    id: UUID
    device_id: UUID
    sequence: int
    entry: Entry
    status_at_receipt: DeviceStatus
    revoked_at_sequence: int | None
    received_at: datetime


@dataclass(frozen=True)
class StrayEntry:
    """An entry kept for review that could not take a number of its own."""

    id: UUID
    device_id: UUID
    sequence: int | None
    entry: Entry
    reason: str
    received_at: datetime

    @classmethod
    def keep(
        cls, device_id: UUID, sequence: int | None, entry: Entry, reason: str, now: datetime
    ) -> "StrayEntry":
        return cls(uuid4(), device_id, sequence, entry, reason, now)


@dataclass(frozen=True)
class ClosedGap:
    """A person's decision that these numbers will never come."""

    device_id: UUID
    first_missing: int
    last_missing: int
    reason: str
    decided_by: UUID
    decided_at: datetime
