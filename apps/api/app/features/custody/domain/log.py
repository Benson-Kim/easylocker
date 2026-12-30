"""One device's log as the server keeps it: which number an entry takes, and what is held."""

import json
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from typing import Any
from uuid import UUID, uuid4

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


class Ambiguous:
    """A JSON object that named a field twice. Two parsers would read it differently."""

    def __init__(self, pairs: Sequence[tuple[str, Any]]) -> None:
        self.pairs = pairs


@dataclass(frozen=True)
class Entry:
    """One entry of a batch. `event` is None when it is not an event of this format."""

    raw: bytes
    event: SignedEvent | None
    claimed_device: Any
    claimed_number: Any

    @classmethod
    def of(cls, sent: Any) -> "Entry":
        raw = json.dumps(sent, separators=(",", ":"), default=_as_pairs).encode()
        fields = sent if isinstance(sent, dict) else {}
        return cls(raw, read_event(sent), fields.get("device_id"), fields.get("sequence"))

    @classmethod
    def stored(cls, raw: bytes) -> "Entry":
        return cls.of(json.loads(raw))

    @property
    def raw_hash(self) -> bytes:
        return sha256(self.raw).digest()

    @property
    def event_hash(self) -> bytes:
        """Leaves the signature out where it can, so signing twice does not look like a clash."""
        return bytes.fromhex(self.event.hash) if self.event else self.raw_hash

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
