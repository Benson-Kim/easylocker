from collections.abc import Callable
from dataclasses import replace

import pytest
from pydantic import ValidationError

from device_sim.clock import DAY_MS
from device_sim.encoding import canonical_json
from device_sim.errors import (
    BatchRefusedError,
    MessageRefusedError,
    NotCanonicalError,
    PowerLostError,
    WrongReporterError,
)
from device_sim.faults import LosePower, SkipSequence
from device_sim.journal import PowerCut
from device_sim.payloads import (
    PAYLOADS,
    CodeRejected,
    Heartbeat,
    HolderRef,
    Manual,
    Movement,
    TakeCustody,
    parse_payload,
)
from device_sim.requests import SyncRequest
from device_sim.stage import Stage, applied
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


def test_custody_is_taken_with_an_approval_and_never_with_names() -> None:
    shared = {
        "parcel_id": "p",
        "leg_id": None,
        "from_holder": HolderRef(kind="RIDER", id="r"),
        "to_holder": HolderRef(kind="OPERATOR", id="platform"),
        "handover_id": "h",
        "reason": "unclaimed",
    }
    with pytest.raises(ValidationError):
        TakeCustody(**shared, approver_ids=("a", "b"))
    stage = Stage("operations")
    operations = stage.operations("hub")
    event = operations.device.record("TAKE_CUSTODY", TakeCustody(**shared, approval_id="a"))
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
        stage.server.exchange(SyncRequest(EventBatch("b", "nobody", 0, ()), "0" * 128))
    assert stage.server.arrivals == []


def test_the_server_refuses_a_request_its_sender_did_not_sign() -> None:
    stage = Stage("forged")
    rider, other = stage.phone("rider"), stage.phone("other")
    rider.device.record("HEARTBEAT", Heartbeat(battery_pct=80, mains=False, unsynced=0))
    (batch,) = rider.device.batches()
    honest = rider.device.sign_batch(batch)
    forged = [
        other.device.sign_request("sync", honest.body),
        rider.device.sign_request("pair", honest.body),
        rider.device.sign_request("sync", honest.body + b" "),
        "",
    ]
    for signature in forged:
        with pytest.raises(BatchRefusedError):
            stage.server.exchange(SyncRequest(batch, signature))
    assert stage.server.arrivals == []
    assert stage.server.exchange(honest).acknowledged_through == 1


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
    for _ in range(2):
        for start in range(0, 3, size):
            ack = stage.deliver(unit, *events[start : start + size])
    assert (ack.acknowledged_through, ack.conflict_at) == (3, None)
    assert stage.server.final_verdict(first).outcome == "APPLY"
    assert stage.server.final_verdict(bad).outcome == "QUARANTINED"


def test_a_foreign_event_at_the_end_does_not_take_the_next_honest_number() -> None:
    stage = Stage("foreign")
    one, two = stage.phone("one"), stage.phone("two")
    first, foreign = one.device.record("HEARTBEAT", BEAT), two.device.record("HEARTBEAT", BEAT)
    assert stage.deliver(one, first, foreign).acknowledged_through == 1
    second = one.device.record("HEARTBEAT", BEAT)
    ack = stage.deliver(one, second)
    assert (ack.acknowledged_through, ack.conflict_at) == (2, None)
    assert stage.server.final_verdict(second).outcome == "APPLY"


def test_a_code_is_never_spent_without_its_event() -> None:
    for point in PowerCut:
        stage = Stage(f"spent-{point.value}")
        desk = stage.desk("shop")
        parcel = stage.parcel("AT_POINT", desk.holder)
        code = stage.issue([desk], parcel, "HANDOVER", desk.holder, parcel.recipient)
        cut = LosePower(point, stage.fault_entropy("cut"))
        stage.break_device(desk, cut)
        with pytest.raises(PowerLostError):
            desk.device.use_code(code.record.grant_id, code.entry)
        desk.device.reboot()
        recorded = [event.kind for event in desk.device.log.events]
        again = desk.device.use_code(code.record.grant_id, code.entry).outcome
        assert (recorded, again) in [([], "ACCEPTED"), (["HANDOVER"], "ALREADY_USED")]


def test_a_gap_is_closed_only_when_it_is_old_and_only_where_there_is_one() -> None:
    stage = Stage("gap")
    unit = stage.phone("one")
    unit.device.record("HEARTBEAT", BEAT)
    stage.sync(unit)
    with pytest.raises(LookupError):
        stage.close_gap(unit, "none")
    SkipSequence(3).apply(unit.device)
    unit.device.record("HEARTBEAT", BEAT)
    stage.sync(unit)
    with pytest.raises(ValueError, match="may still come"):
        stage.close_gap(unit, "too early")
    stage.clock.advance(DAY_MS)
    stage.close_gap(unit, "numbering fault")
    (decision,) = stage.server.gap_decisions
    assert (decision.missing, decision.reason) == ((2, 3, 4), "numbering fault")
    assert stage.sync(unit)


@pytest.mark.parametrize(
    ("stated_ago_ms", "flags"),
    [
        (0, ()),
        (7 * DAY_MS, ()),
        (7 * DAY_MS + 1, ("STATED_TIME_SUSPECT",)),
        (-1, ("STATED_TIME_SUSPECT",)),
    ],
)
def test_a_paper_time_is_checked_by_itself(stated_ago_ms: int, flags: tuple[str, ...]) -> None:
    stage = Stage("paper")
    phone, desk = stage.phone("rider"), stage.desk("desk")
    parcel = stage.parcel("IN_TRANSIT", phone.holder)
    event = desk.device.record(
        "MANUAL",
        Manual(
            parcel_id=parcel.parcel_id,
            leg_id=parcel.leg_id,
            from_holder=phone.holder,
            to_holder=desk.holder,
            handover_id=parcel.handover_id,
            keyed_by="clerk",
            paper_code=parcel.paper_code,
            stated_at_ms=stage.clock.now_ms() - stated_ago_ms,
        ),
    )
    stage.sync(desk)
    assert stage.server.final_verdict(event) == applied(*flags)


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
