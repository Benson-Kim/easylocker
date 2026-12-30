from collections.abc import Sequence
from dataclasses import dataclass
from uuid import UUID, uuid4

from app.features.custody.domain.exception import CustodyException, ExceptionKind
from app.features.custody.domain.log import (
    FARTHEST_AHEAD,
    Entry,
    Held,
    StoredEvent,
    StrayEntry,
    assign_numbers,
    to_ms,
)
from app.features.custody.domain.outcome import (
    GAP_CLOSED,
    TOO_FAR_AHEAD,
    Became,
    WhyNotDone,
    as_told,
)
from app.features.custody.domain.payloads import read_payload
from app.features.custody.ports import EventLog, Exceptions
from app.features.devices.commands import Device, DeviceLogs
from app.shared.request_context import RequestContext
from easylocker_rules import GENESIS_HASH, Decision, Receipt, judge_envelope
from easylocker_rules import Device as RuleDevice


@dataclass(frozen=True)
class Placed:
    """Where one entry went. `refused` says why it was not stored under the number, if so."""

    number: int | None
    outcome: Became | None = None
    refused: WhyNotDone | None = None
    clashes: bool = False


def rule_status(device: Device) -> RuleDevice:
    revoked = device.revocation
    return RuleDevice(
        id=str(device.id),
        status_at_receipt=device.status.value.upper(),  # type: ignore[arg-type]
        revoked_at_sequence=revoked.after_sequence if revoked else None,
    )


class ReceiveBatch:
    """Stores what a device sent, before anything is judged. The device's row stays locked, so
    two posts of one batch, or a revocation, cannot come in between."""

    def __init__(
        self,
        context: RequestContext,
        devices: DeviceLogs,
        log: EventLog,
        exceptions: Exceptions,
    ) -> None:
        self._context = context
        self._devices = devices
        self._log = log
        self._exceptions = exceptions

    def run(self, device_id: UUID, entries: Sequence[Entry]) -> list[Placed]:
        device = self._devices.lock(device_id)
        device.heard_from(self._context.now())
        before = self._log.held(device_id, device.log.acknowledged_through, entries)
        numbers = assign_numbers(device_id, entries, before)
        hashes, unreadable = dict(before.hashes), set(before.unreadable)
        new: list[StoredEvent] = []
        placed: list[Placed] = []
        for number, entry in zip(numbers, entries, strict=True):
            held = Held(before.acknowledged_through, hashes, unreadable, before.ahead)
            stored = self._new_event(device, number, entry, held)
            if stored is None:
                placed.append(self._not_new(device, number, entry, held))
                continue
            new.append(stored)
            hashes[stored.sequence] = entry.event_hash
            if entry.event is None:
                unreadable.add(stored.sequence)
            placed.append(Placed(number))
        self._log.add(new)
        ahead = {*before.ahead, *(event.sequence for event in new)}
        after = Held(before.acknowledged_through, hashes, unreadable, ahead)
        device.hold(after.contiguous_through(), max(ahead, default=0))
        self._devices.save(device)
        return placed

    def _new_event(
        self, device: Device, number: int | None, entry: Entry, held: Held
    ) -> StoredEvent | None:
        first, last = held.acknowledged_through + 1, held.acknowledged_through + FARTHEST_AHEAD
        if number is None or number in held.hashes or not first <= number <= last:
            return None
        standing = rule_status(device)
        return StoredEvent(
            uuid4(),
            device.id,
            number,
            entry,
            standing.status_at_receipt,
            standing.revoked_at_sequence,
            self._context.now(),
        )

    def _not_new(self, device: Device, number: int | None, entry: Entry, held: Held) -> Placed:
        if number is None:
            if entry.event is None:
                return self._stray(device, None, entry, "MALFORMED")
            return self._stray(device, None, entry, "BAD_SIGNATURE", flag=True)
        if number not in held.hashes:
            if number <= held.acknowledged_through:
                return self._stray(device, number, entry, GAP_CLOSED)
            return self._stray(device, number, entry, TOO_FAR_AHEAD)
        decision = self._judge_repeat(device, number, entry, held)
        clashes = held.hashes[number] != entry.event_hash
        if clashes:
            reason = decision.reason or "SEQUENCE_REUSED"
            return self._stray(
                device, number, entry, reason, flag="FLAG_DEVICE" in decision.flags, clashes=True
            )
        if decision.reason and "FLAG_DEVICE" in decision.flags:
            device.flag(decision.reason, self._context.now())
        return Placed(number, as_told(decision), decision.reason)

    def _judge_repeat(self, device: Device, number: int, entry: Entry, held: Held) -> Decision:
        event = entry.event
        if event is None or read_payload(event.kind, event.payload, event.occurred_at_ms) is None:
            return Decision("QUARANTINED", "MALFORMED")
        receipt = Receipt(
            sequence=number,
            signature_valid=event.is_signed_by(device.key.public),
            prev_hash_matches=links_to(event.prev_hash, number, held),
            sequence_status=(
                "SAME_EVENT" if held.hashes[number] == entry.event_hash else "DIFFERENT_EVENT"
            ),
            received_at_ms=to_ms(self._context.now()),
            previous_effective_at_ms=None,
        )
        decision = judge_envelope(receipt, rule_status(device))
        if decision is None:
            raise AssertionError("a taken number always has an outcome")
        return decision

    def _stray(
        self,
        device: Device,
        number: int | None,
        entry: Entry,
        reason: WhyNotDone,
        *,
        flag: bool = False,
        clashes: bool = False,
    ) -> Placed:
        now = self._context.now()
        if flag:
            device.flag(reason, now)
        stray = StrayEntry.keep(device.id, number, entry, reason, now)
        if self._log.add_stray(stray):
            self._exceptions.add(
                CustodyException.open(
                    ExceptionKind.QUARANTINED,
                    now,
                    device_id=device.id,
                    stray_event_id=stray.id,
                    detail=reason,
                )
            )
        return Placed(number, "QUARANTINED", reason, clashes)


def links_to(prev_hash: str, number: int, held: Held) -> bool:
    """True when there is nothing to compare with: no event before it, or an unreadable one."""
    if number == 1:
        return prev_hash == GENESIS_HASH
    before = held.hashes.get(number - 1)
    return before is None or number - 1 in held.unreadable or before.hex() == prev_hash
