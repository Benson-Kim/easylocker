from collections.abc import Callable
from dataclasses import replace

import pytest
from pydantic import ValidationError

from device_sim.encoding import canonical_json
from device_sim.errors import (
    BatchRefusedError,
    MessageRefusedError,
    NotCanonicalError,
    WrongReporterError,
)
from device_sim.payloads import (
    PAYLOADS,
    CodeRejected,
    Heartbeat,
    HolderRef,
    Movement,
    TakeCustody,
    parse_payload,
)
from device_sim.stage import Stage
from device_sim.wire import DeviceEvent, EventBatch
from easylocker_rules import CodeEntry

BEAT = Heartbeat(battery_pct=80, mains=False, unsynced=0)


def test_canonical_form_is_sorted_compact_utf8_and_refuses_fractions() -> None:
    assert (
        canonical_json({"b": 1, "a": ["é", None, True]}) == '{"a":["é",null,true],"b":1}'.encode()
    )
    with pytest.raises(NotCanonicalError):
        canonical_json({"a": [{"b": 1.0}]})
    with pytest.raises(NotCanonicalError):
        canonical_json({1: "a"})  # type: ignore[dict-item]


@pytest.mark.parametrize("kind", sorted(PAYLOADS))
def test_every_kind_refuses_an_unknown_field(kind: str) -> None:
    assert parse_payload(kind, {"surprise": 1}) is None


def test_unknown_kind_does_not_parse() -> None:
    assert parse_payload("CORRECTIVE", {}) is None


def test_custody_is_taken_by_two_different_people() -> None:
    shared = {
        "parcel_id": "p",
        "leg_id": None,
        "from_holder": HolderRef(kind="RIDER", id="r"),
        "to_holder": HolderRef(kind="OPERATOR", id="platform"),
        "handover_id": "h",
        "reason": "unclaimed",
    }
    with pytest.raises(ValidationError):
        TakeCustody(**shared, approver_ids=("a", "a"))
    stage = Stage("operations")
    operations = stage.operations("hub")
    event = operations.device.record("TAKE_CUSTODY", TakeCustody(**shared, approver_ids=("a", "b")))
    assert event.kind == "TAKE_CUSTODY"


def test_a_device_records_only_movements_it_is_part_of() -> None:
    stage = Stage("sides")
    phone, other = stage.phone("one"), stage.phone("two")
    parcel = stage.parcel("IN_TRANSIT", other.holder)
    with pytest.raises(WrongReporterError):
        stage.move(phone, parcel, other.holder, stage.location())
    with pytest.raises(WrongReporterError):
        phone.device.record("TRANSFER", BEAT)
    assert phone.device.log.last_sequence == 0


def test_a_wrong_code_is_logged_and_moves_nothing() -> None:
    stage = Stage("codes")
    desk = stage.desk("shop")
    parcel = stage.parcel("AT_POINT", desk.holder)
    code = stage.issue([desk], parcel, "HANDOVER", desk.holder, parcel.recipient)
    grant_id = code.record.grant_id
    wrong = CodeEntry("0000", code.entry.phone_suffix)
    assert desk.device.use_code(grant_id, wrong).event.kind == "CODE_REJECTED"
    accepted = desk.device.use_code(grant_id, code.entry)
    assert accepted.outcome == "ACCEPTED"
    assert isinstance(parse_payload("HANDOVER", accepted.event.payload), Movement)
    assert desk.device.use_code(grant_id, code.entry).outcome == "ALREADY_USED"


def test_grant_batches_must_be_genuine_addressed_and_in_order() -> None:
    stage = Stage("batches")
    desk, other = stage.desk("shop"), stage.desk("other")
    first, second = desk.platform.grant_batch(), desk.platform.grant_batch()
    with pytest.raises(MessageRefusedError):
        desk.device.accept_grants(other.platform.grant_batch())
    with pytest.raises(MessageRefusedError):
        desk.device.accept_grants(second)
    assert desk.device.accept_grants(first) == 1
    assert desk.device.accept_grants(first) == 1
    assert desk.device.accept_grants(second) == 2


def test_a_revoked_grant_can_no_longer_be_used_once_the_device_hears() -> None:
    stage = Stage("revoked")
    desk = stage.desk("shop")
    parcel = stage.parcel("AT_POINT", desk.holder)
    code = stage.issue([desk], parcel, "HANDOVER", desk.holder, parcel.recipient)
    stage.revoke_grant(code, reaches=[desk])
    with pytest.raises(MessageRefusedError):
        desk.device.use_code(code.record.grant_id, code.entry)


def test_the_server_refuses_a_batch_from_nobody() -> None:
    stage = Stage("refused")
    with pytest.raises(BatchRefusedError):
        stage.server.exchange(EventBatch("b", "nobody", 0, ()))
    assert stage.server.arrivals == []


Change = Callable[[DeviceEvent], DeviceEvent]
POISON: dict[str, Change] = {
    "fraction": lambda event: replace(event, payload={"battery_pct": 80.0}),
    "beyond the largest number": lambda event: replace(event, payload={"n": 2**53}),
    "half a character": lambda event: replace(event, payload={"name": "\ud83d"}),
    "too deep": lambda event: replace(event, payload={"a": [[[[[[[[[[[[[[[[1]]]]]]]]]]]]]]]]}),
    "unknown format": lambda event: replace(event, v=2),
    "unknown algorithm": lambda event: replace(event, alg="none"),
    "number as text": lambda event: replace(event, sequence="2"),
    "no payload": lambda event: replace(event, payload=None),
    "another device": lambda event: replace(event, device_id="somebody-else"),
    "another device and a far number": lambda event: replace(
        event, device_id="somebody-else", sequence=900
    ),
}


@pytest.mark.parametrize("size", [1, 2, 3])
@pytest.mark.parametrize("name", POISON)
def test_one_bad_entry_is_quarantined_and_blocks_nothing(name: str, size: int) -> None:
    stage = Stage("poison")
    unit = stage.phone("one")
    first, second, third = (unit.device.record("HEARTBEAT", BEAT) for _ in range(3))
    bad = POISON[name](second)
    events = (first, bad, third)
    for start in range(0, 3, size):
        batch = EventBatch(f"b{start}", unit.device.device_id, 0, events[start : start + size])
        ack = stage.server.exchange(batch)
        assert stage.server.exchange(batch).acknowledged_through == ack.acknowledged_through
    assert (ack.acknowledged_through, ack.conflict_at) == (3, None)
    assert stage.server.final_verdict(first).outcome == "APPLY"
    assert stage.server.final_verdict(bad).outcome == "QUARANTINED"


def test_an_absent_field_is_refused_and_null_is_not() -> None:
    whole = CodeRejected(reason="WRONG_CODE").to_wire()
    assert whole == {"reason": "WRONG_CODE", "grant_id": None}
    assert parse_payload("CODE_REJECTED", whole) is not None
    assert parse_payload("CODE_REJECTED", {"reason": "WRONG_CODE"}) is None


def test_sync_resumes_after_the_last_acknowledged_number() -> None:
    stage = Stage("resume")
    phone = stage.phone("one")
    for _ in range(3):
        phone.device.record("HEARTBEAT", BEAT)
    stage.sync(phone)
    phone.device.reboot()
    phone.device.record("HEARTBEAT", BEAT)
    stage.sync(phone)
    assert [[e.sequence for e in batch.events] for _, batch in stage.received] == [[1, 2, 3], [4]]
