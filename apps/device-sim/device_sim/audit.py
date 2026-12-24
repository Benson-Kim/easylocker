from collections.abc import Iterable, Mapping
from enum import Enum

from device_sim.clock import MINUTE_MS
from device_sim.payloads import parse_payload
from device_sim.signing import PublicKey
from device_sim.wire import GENESIS_HASH, DeviceEvent, EventBatch


class Defect(Enum):
    REDELIVERED = "redelivered"
    OUT_OF_ORDER = "out_of_order"
    GAP = "gap"
    FORKED = "forked"
    FOREIGN = "foreign"
    BAD_SIGNATURE = "bad_signature"
    BROKEN_CHAIN = "broken_chain"
    MALFORMED = "malformed"
    CLOCK_AHEAD = "clock_ahead"
    CLOCK_WENT_BACK = "clock_went_back"


def find_defects(
    received: Iterable[tuple[int, EventBatch]],
    keys: Mapping[str, PublicKey],
    clock_skew_ms: int = 10 * MINUTE_MS,
) -> frozenset[Defect]:
    """Everything wrong with a stream of batches, given as (received at, batch)."""
    defects: set[Defect] = set()
    logs: dict[str, dict[int, DeviceEvent]] = {}
    for received_at_ms, batch in received:
        log = logs.setdefault(batch.device_id, {})
        for event in batch.events:
            if event.device_id != batch.device_id:
                defects.add(Defect.FOREIGN)
                continue
            known = log.get(event.sequence)
            if known is not None:
                same = known.hash == event.hash
                defects.add(Defect.REDELIVERED if same else Defect.FORKED)
                continue
            if log and event.sequence < max(log):
                defects.add(Defect.OUT_OF_ORDER)
            log[event.sequence] = event
            if not event.is_signed_by(keys[event.device_id]):
                defects.add(Defect.BAD_SIGNATURE)
            if parse_payload(event.kind, event.payload) is None:
                defects.add(Defect.MALFORMED)
            if event.occurred_at_ms > received_at_ms + clock_skew_ms:
                defects.add(Defect.CLOCK_AHEAD)
    for log in logs.values():
        defects |= _defects_in_order([log[sequence] for sequence in sorted(log)])
    return frozenset(defects)


def _defects_in_order(events: list[DeviceEvent]) -> set[Defect]:
    defects: set[Defect] = set()
    previous: DeviceEvent | None = None
    for event in events:
        if event.sequence != (previous.sequence if previous else 0) + 1:
            defects.add(Defect.GAP)
        if event.prev_hash != (previous.hash if previous else GENESIS_HASH):
            defects.add(Defect.BROKEN_CHAIN)
        if previous and event.occurred_at_ms < previous.occurred_at_ms:
            defects.add(Defect.CLOCK_WENT_BACK)
        previous = event
    return defects
