from dataclasses import replace
from datetime import timedelta
from uuid import uuid4

import pytest
from psycopg.errors import DatabaseError

from app.features.access_grants.commands.on_devices import ArmGrant
from app.shared.errors import Conflict, NotFound, ValidationFailed
from device_sim.messages import GrantBatch, GrantRecord
from device_sim.signing import PublicKey
from easylocker_rules import (
    CodeEntry,
    CustodyContext,
    CustodyEvent,
    CustodySettings,
    Device,
    Holder,
    Receipt,
    VerifierState,
    judge_event,
    make_verifier,
    verify_handover_code,
)
from easylocker_rules import Parcel as ParcelInRule

MINUTE_MS = 60_000


@pytest.fixture
def record(parcel, codes):
    stored = parcel("READY")
    codes.follow(stored)
    return stored


@pytest.fixture
def grant(record, codes):
    return codes.live(record, "collect")


def ms(moment) -> int:
    return round(moment.timestamp() * 1000)


def as_received(stored) -> GrantBatch:
    wire = stored.to_wire()
    arm = tuple(GrantRecord.from_wire(item) for item in wire.pop("arm"))
    return GrantBatch(**{**wire, "arm": arm, "revoke": tuple(wire["revoke"])})


def platform_key(codes) -> PublicKey:
    return PublicKey("ed25519", codes.signer._key.public_key().public_bytes_raw())


def custody_verdict(codes, record, row, device_id, hand_off, at):
    """What the shared custody rule says of an offline event, with what this feature answers."""
    with codes.custody() as custody:
        rule_grant = custody.for_event(row.id, device_id, hand_off.handover_id)
    event = CustodyEvent(
        "COLLECT",
        record.id,
        str(row.leg_id),
        hand_off.from_holder,
        hand_off.to_holder,
        str(hand_off.handover_id),
        str(row.id),
        ms(at),
    )
    device = Device(str(device_id), "ACTIVE", rider_id=hand_off.to_holder.id)
    receipt = Receipt(1, True, True, "NEW", ms(codes.clock.now()), None)
    seller = Holder("SELLER", record.seller_organisation_id)
    context = CustodyContext(
        device,
        ParcelInRule("READY", seller),
        "COLLECT",
        rule_grant,
        False,
        None,
        CustodySettings(10 * MINUTE_MS, 10 * MINUTE_MS, 24 * 60 * MINUTE_MS),
    )
    return judge_event(event, receipt, context)


def test_the_device_can_check_the_signature_and_then_the_code(record, grant, codes) -> None:
    device_id = codes.devices.enrol()
    code = codes.code_of(grant)
    made = codes.arm(device_id, grant, record)
    received = as_received(made.batch)

    assert received.is_signed_by(platform_key(codes))
    assert not replace(received, device_id=str(uuid4())).is_signed_by(platform_key(codes))
    assert not replace(received, arm=()).is_signed_by(platform_key(codes))
    (armed,) = received.arm
    assert (armed.grant_id, armed.purpose, armed.parcel_id) == (
        str(grant.id),
        "COLLECT",
        record.id,
    )
    secret, now = codes.devices.keys[device_id], ms(codes.clock.now())
    for typed, outcome in ((code, "ACCEPTED"), ("000000", "WRONG_CODE")):
        entry = CodeEntry(typed, None)
        checked = verify_handover_code(secret, armed.to_rule(), entry, VerifierState(), now)
        assert checked.outcome == outcome
    late = verify_handover_code(
        secret, armed.to_rule(), CodeEntry(code, None), VerifierState(), armed.expires_at_ms
    )
    assert late.outcome == "EXPIRED"


def test_each_device_gets_a_verifier_of_its_own(record, grant, codes) -> None:
    code, seen = codes.code_of(grant), {grant.verifier.hex()}
    for _ in range(2):
        device_id = codes.devices.enrol()
        (armed,) = as_received(codes.arm(device_id, grant, record).batch).arm
        entry = CodeEntry(code, None)
        assert armed.verifier == make_verifier(
            codes.devices.keys[device_id], armed.to_rule().terms, entry
        )
        seen.add(armed.verifier)
    assert len(seen) == 3


def test_a_verifier_never_outlives_the_offline_cap(record, grant, codes) -> None:
    made = codes.arm(codes.devices.enrol(), grant, record)
    (armed,) = made.batch.to_wire()["arm"]
    assert armed["expires_at_ms"] <= ms(codes.clock.now() + timedelta(hours=72))


def test_batches_are_numbered_per_device_and_repeat_until_acknowledged(
    parcel, codes, record, grant
) -> None:
    device_id, other = codes.devices.enrol(), codes.devices.enrol()
    first = codes.arm(device_id, grant, record).batch
    assert codes.arm(device_id, grant, record).skipped == (grant.id,)
    assert codes.arm(other, grant, record).batch.batch.sequence == 1
    second_parcel = parcel("READY")
    codes.follow(second_parcel)
    second = codes.arm(device_id, codes.live(second_parcel, "collect"), second_parcel).batch
    assert (first.batch.sequence, second.batch.sequence) == (1, 2)

    with codes.batches() as batches:
        again = batches.waiting(device_id, 0)
    assert [item.to_wire() for item in again] == [first.to_wire(), second.to_wire()]
    with codes.batches() as batches:
        assert batches.acknowledge(device_id, 1) == 1
        assert batches.acknowledge(device_id, 1) == 0
        assert [item.batch.sequence for item in batches.waiting(device_id, 1)] == [2]
        with pytest.raises(Conflict):
            batches.acknowledge(device_id, 3)


def test_a_grant_is_armed_only_when_the_device_says_so(record, grant, codes) -> None:
    device_id = codes.devices.enrol()
    made = codes.arm(device_id, grant, record)
    assert codes.rows()[0].status == "pushed"
    with codes.batches() as batches:
        batches.acknowledge(device_id, made.batch.batch.sequence)
    assert codes.rows()[0].status == "armed"


def test_a_device_that_is_not_active_gets_nothing(record, grant, codes) -> None:
    with pytest.raises(Conflict) as refused:
        codes.arm(uuid4(), grant, record)
    assert refused.value.code == "device_not_active"


def test_an_unknown_grant_cannot_be_armed(record, grant, codes, hand_offs) -> None:
    wanted = ArmGrant(uuid4(), hand_offs(grant, record))
    with codes.batches() as batches, pytest.raises(NotFound):
        batches.make(codes.devices.enrol(), [wanted])


def test_a_hand_off_the_code_does_not_prove_is_refused(
    record, grant, codes, parcel, hand_offs
) -> None:
    waiting = parcel("AT_POINT")
    codes.follow(waiting)

    wrong = hand_offs(codes.live(waiting, "handover"), waiting)
    with pytest.raises(ValidationFailed):
        codes.arm(codes.devices.enrol(), grant, record, hand_off=wrong)
    assert codes.rows(record)[0].status == "issued"


def test_a_device_hears_of_every_grant_that_closed(record, grant, codes, moved) -> None:
    device_id, _ = codes.armed(grant, record)
    moved(record, status="CANCELLED")

    with codes.batches() as batches:
        batch = batches.make(device_id).batch
    assert as_received(batch).revoke == (str(grant.id),)
    assert as_received(batch).is_signed_by(platform_key(codes))
    with codes.batches() as batches:
        assert batches.make(device_id).batch is None


def test_an_offline_use_is_judged_applied_and_consumed_once(record, grant, codes) -> None:
    device_id, hand_off = codes.armed(grant, record)
    at = codes.clock.now()
    assert custody_verdict(codes, record, grant, device_id, hand_off, at).outcome == "APPLY"
    for _ in range(2):
        with codes.custody() as custody:
            custody.consume(grant.id, device_id, hand_off.handover_id, at)
    (row,) = codes.rows()
    assert (row.status, row.consumed_handover_id) == ("consumed", hand_off.handover_id)
    assert row.code_ciphertext is None
    other = replace(hand_off, handover_id=uuid4())
    assert custody_verdict(codes, record, grant, device_id, other, at).outcome != "APPLY"


def test_a_code_typed_online_counts_unused_for_its_own_event_once(record, grant, codes) -> None:
    device_id, hand_off = codes.armed(grant, record)
    at = codes.clock.now()
    assert codes.redeem(grant, codes.code_of(grant), hand_off.handover_id).accepted

    other = replace(hand_off, handover_id=uuid4())
    assert custody_verdict(codes, record, grant, device_id, other, at).outcome != "APPLY"
    assert custody_verdict(codes, record, grant, device_id, hand_off, at).outcome == "APPLY"
    with codes.custody() as custody:
        custody.consume(grant.id, device_id, hand_off.handover_id, at)
        spent = custody.for_event(grant.id, device_id, hand_off.handover_id)
    assert spent.consumed
    assert codes.rows()[0].custody_event_due is False


def test_a_device_that_never_had_the_grant_proves_nothing(record, grant, codes) -> None:
    _, hand_off = codes.armed(grant, record)
    with codes.custody() as custody:
        assert custody.for_event(grant.id, codes.devices.enrol(), hand_off.handover_id) is None
        assert custody.for_event(uuid4(), codes.devices.enrol(), hand_off.handover_id) is None


def test_a_use_after_the_offline_cap_is_not_applied(record, grant, codes, clock) -> None:
    device_id, hand_off = codes.armed(grant, record)
    clock.advance(timedelta(hours=72, minutes=30))
    verdict = custody_verdict(codes, record, grant, device_id, hand_off, clock.now())
    assert verdict.outcome != "APPLY"


def test_a_revoked_code_used_offline_is_a_known_risk(
    record, grant, codes, moved, clock, query
) -> None:
    device_id, hand_off = codes.armed(grant, record)
    used_at = clock.now()
    clock.advance(timedelta(minutes=5))
    moved(record, status="CANCELLED")
    with codes.custody() as custody:
        custody.consume(grant.id, device_id, hand_off.handover_id, used_at)

    actions = [row[0] for row in query("SELECT action FROM audit_entry")]
    assert "access_grant.used_after_closing" in actions
    assert codes.rows()[0].consumed_handover_id == hand_off.handover_id


def test_an_old_code_used_offline_retires_the_code_that_replaced_it(
    record, grant, codes, clock
) -> None:

    device_id, hand_off = codes.armed(grant, record)
    used_at = clock.now()
    clock.advance(timedelta(hours=73))
    codes.expire()
    codes.deliver()
    assert codes.live(record, "collect").generation == 2
    with codes.custody() as custody:
        custody.consume(grant.id, device_id, hand_off.handover_id, used_at)

    old, new = sorted(codes.rows(record), key=lambda row: row.generation)
    assert (old.consumed_handover_id, new.status) == (hand_off.handover_id, "revoked")
    assert new.code_ciphertext is None


def test_wrong_codes_on_devices_lock_the_grant_everywhere(record, grant, codes, query) -> None:
    code = codes.code_of(grant)
    first, _ = codes.armed(grant, record)
    second, _ = codes.armed(grant, record)
    with codes.custody() as custody:
        assert custody.reject(grant.id, first, 1)
        assert not custody.reject(grant.id, first, 1)
        assert not custody.reject(grant.id, uuid4(), 1)
        for sequence in (2, 5):
            assert custody.reject(grant.id, first, sequence)
        for sequence in (1, 2):
            assert custody.reject(grant.id, second, sequence)

    (row,) = codes.rows()
    assert (row.status, row.attempts, row.code_ciphertext) == ("locked", 5, None)
    assert codes.redeem(grant, code).reason == "locked"
    assert sorted(
        query("SELECT device_id, last_rejection_sequence FROM grant_batch_item")
    ) == sorted([(first, 5), (second, 2)])
    assert query("SELECT count(*) FROM grant_rejection") == [(5,)]
    with codes.batches() as batches:
        assert batches.make(first).batch.batch.revoke == (grant.id,)


def test_a_lost_device_ends_its_codes_and_the_parcel_gets_new_ones(
    record, grant, codes, parcel, inbox
) -> None:
    device_id, _ = codes.armed(grant, record)
    untouched = parcel("READY")
    codes.follow(untouched)
    with codes.custody() as custody:
        assert custody.revoke_all_on(device_id) == 1
        assert custody.revoke_all_on(device_id) == 0
    codes.deliver()

    assert [row.status for row in codes.rows(record)] == ["revoked", "issued"]
    assert codes.rows(untouched)[0].status == "issued"
    assert codes.code_of(codes.live(record, "collect")) in inbox.codes


def test_rejections_are_never_edited(record, grant, codes, database) -> None:
    codes.redeem(grant, "000000")
    for change in ("UPDATE grant_rejection SET created_at = now()", "DELETE FROM grant_rejection"):
        with (
            database.cluster.connect_admin(database.name) as connection,
            pytest.raises(DatabaseError),
        ):
            connection.execute(change)
