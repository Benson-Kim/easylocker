from collections.abc import Callable, Sequence
from typing import Any

from device_sim.encoding import JsonObject
from device_sim.journal import DurableState, Journal
from device_sim.signing import SigningKey
from device_sim.wire import GENESIS_HASH, DeviceEvent

_SYNC = "sync"


class EventLog:
    """One device's signed chain. An event exists once its journal record is complete."""

    def __init__(
        self, device_id: str, key: SigningKey, journal: Journal, state: DurableState
    ) -> None:
        self._device_id = device_id
        self._key = key
        self._journal = journal
        self._state = state
        self._events: list[DeviceEvent] = []
        self._by_key: dict[str, DeviceEvent] = {}
        self._skip = 0
        self._reload()

    @property
    def events(self) -> Sequence[DeviceEvent]:
        return tuple(self._events)

    @property
    def last_sequence(self) -> int:
        return self._events[-1].sequence if self._events else 0

    @property
    def acknowledged_through(self) -> int:
        return int((self._state.load(_SYNC) or {"acknowledged_through": 0})["acknowledged_through"])

    def append(
        self, kind: str, payload: JsonObject, occurred_at_ms: int, idempotency_key: str
    ) -> DeviceEvent:
        """Return the stored event. Asking again with the same key returns the first one."""
        existing = self._by_key.get(idempotency_key)
        if existing is not None:
            return existing
        event = DeviceEvent(
            device_id=self._device_id,
            sequence=self.last_sequence + 1 + self._skip,
            kind=kind,
            payload=payload,
            occurred_at_ms=occurred_at_ms,
            idempotency_key=idempotency_key,
            prev_hash=self._events[-1].hash if self._events else GENESIS_HASH,
        ).signed_with(self._key)
        self._journal.write({"event": event.to_wire()})
        self._skip = 0
        self._remember(event)
        return event

    def unacknowledged(self) -> Sequence[DeviceEvent]:
        through = self.acknowledged_through
        return tuple(event for event in self._events if event.sequence > through)

    def acknowledge(self, through: int) -> None:
        if through > self.acknowledged_through:
            self._state.save(_SYNC, {"acknowledged_through": through})

    def skip_numbers(self, count: int) -> None:
        self._skip += count

    def alter(self, sequence: int, change: Callable[[DeviceEvent], DeviceEvent]) -> None:
        """Change a stored event without signing it again."""

        def altered(record: dict[str, Any]) -> JsonObject:
            if "event" not in record or record["event"]["sequence"] != sequence:
                return record
            return {"event": change(DeviceEvent.from_wire(record["event"])).to_wire()}

        self._journal.rewrite(altered)
        self._reload()

    def _reload(self) -> None:
        self._events.clear()
        self._by_key.clear()
        for record in self._journal.records():
            if "event" in record:
                self._remember(DeviceEvent.from_wire(record["event"]))

    def _remember(self, event: DeviceEvent) -> None:
        self._events.append(event)
        self._by_key[event.idempotency_key] = event
