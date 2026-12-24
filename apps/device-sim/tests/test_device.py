import pytest
from pydantic import ValidationError

from device_sim.encoding import canonical_json
from device_sim.errors import BatchRefusedError, MessageRefusedError, WrongReporterError
from device_sim.payloads import (
    PAYLOADS,
    Heartbeat,
    HolderRef,
    Movement,
    TakeCustody,
    parse_payload,
)
from device_sim.signing import SigningKey
from device_sim.stage import Stage
from device_sim.wire import GENESIS_HASH, DeviceEvent, EventBatch
from easylocker_rules import CodeEntry

BEAT = Heartbeat(battery_pct=80, mains=False, unsynced=0)


def test_signature_and_hash_of_a_fixed_event_do_not_change() -> None:
    event = DeviceEvent(
        device_id="d1",
        sequence=1,
        kind="HEARTBEAT",
        payload=BEAT.to_wire(),
        occurred_at_ms=1_799_010_000_000,
        idempotency_key="k1",
        prev_hash=GENESIS_HASH,
    ).signed_with(SigningKey(bytes(32)))
    assert event.hash == "ef47c86be852e09d05c579ef2707b9937182fb8fe57873a6835c42a79b07e2ac"
    assert event.signature == (
        "7b6fb2c06cc8a968efaa8488960b6f0bbd76597e931f49848031795eaf9c6d21"
        "7dbe28621c532470dc61309896ecac45f8c879f92942d93111a542c6f601b20a"
    )


def test_canonical_form_is_sorted_compact_utf8_and_refuses_fractions() -> None:
    assert (
        canonical_json({"b": 1, "a": ["é", None, True]}) == '{"a":["é",null,true],"b":1}'.encode()
    )
    with pytest.raises(TypeError):
        canonical_json({"a": [{"b": 1.0}]})
    with pytest.raises(TypeError):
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


def test_the_server_refuses_a_batch_from_nobody_or_of_mixed_origin() -> None:
    stage = Stage("refused")
    one, two = stage.phone("one"), stage.phone("two")
    event = one.device.record("HEARTBEAT", BEAT)
    with pytest.raises(BatchRefusedError):
        stage.server.exchange(EventBatch("b", "nobody", 0, ()))
    with pytest.raises(BatchRefusedError):
        stage.server.exchange(EventBatch("b", two.device.device_id, 0, (event,)))
    assert stage.server.arrivals == []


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
