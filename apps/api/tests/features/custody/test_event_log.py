"""What happens to a device's log when it is resent, broken, forged, late, or sent twice at once."""

import json
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import timedelta
from random import Random
from uuid import UUID, uuid4

import psycopg
import pytest
from devdb.custody import OPERATOR

from app.features.devices.commands import Purpose, request_message
from app.features.parcels.domain.errors import InvalidParcelDataError
from app.shared.errors import Unavailable
from app.shared.logs import configure_logging
from device_sim.signing import SigningKey

HELD = ["device_event", "device_event_outcome", "custody_event", "custody_exception", "access_log"]


def test_duplicate_batch_is_noop(crew, rows):
    phone, desk = crew.phone(), crew.desk()
    parcel = crew.parcel(phone.holder)
    batch = crew.batch(phone, crew.move(phone, parcel, phone, desk), crew.beat(phone))
    first = crew.world.post(phone.id, batch).json()
    kept = {table: rows(table) for table in [*HELD, "parcel_event", "outbox"]}
    again = crew.world.post(phone.id, batch).json()
    assert [result["outcome"] for result in first["results"]] == ["APPLIED", "APPLIED"]
    assert [result["outcome"] for result in again["results"]] == ["DUPLICATE", "DUPLICATE"]
    assert (again["acknowledged_through"], again["conflict_at"]) == (2, None)
    assert {table: rows(table) for table in kept} == kept


def test_one_batch_posted_many_times_at_once_applies_once(crew, rows):
    phone, desk = crew.phone(), crew.desk()
    parcels = [crew.parcel(phone.holder) for _ in range(3)]
    batch = crew.batch(phone, *(crew.move(phone, parcel, phone, desk) for parcel in parcels))
    with ThreadPoolExecutor(6) as pool:
        answers = list(pool.map(lambda _: crew.world.post(phone.id, batch), range(6)))
    assert {answer.status_code for answer in answers} == {200}
    assert {answer.json()["acknowledged_through"] for answer in answers} == {3}
    assert (rows("device_event"), rows("custody_event"), rows("custody_exception")) == (3, 3, 0)
    assert all(crew.world.holder_of(parcel)[2] == desk.holder.id for parcel in parcels)


def test_two_devices_take_one_parcel_at_the_same_moment(crew):
    phone, first, second = crew.phone(), crew.desk(), crew.desk()
    parcel = crew.parcel(phone.holder)
    batches = [
        (desk.id, crew.batch(desk, crew.move(desk, parcel, phone, desk)))
        for desk in (first, second)
    ]
    with ThreadPoolExecutor(2) as pool:
        answers = list(pool.map(lambda sent: crew.world.post(*sent).json(), batches))
    outcomes = sorted(answer["results"][0]["outcome"] for answer in answers)
    assert outcomes == ["APPLIED", "PENDING"]
    assert len(crew.chain(parcel)) == 1


def test_custody_property_one_holder(crew):
    """Random hand-offs, true and false, sent in random pieces by devices in random order."""
    chance = Random(7)  # noqa: S311
    units = [crew.phone(), crew.phone(), crew.desk(), crew.desk()]
    parcels = {crew.parcel(units[0].holder): units[0].holder.id for _ in range(3)}
    waiting: dict[str, list] = {unit.id: [] for unit in units}
    for _ in range(40):
        reporter, other = chance.sample(units, 2)
        ends = [reporter, other] if chance.random() < 0.5 else [other, reporter]
        event = crew.move(reporter, chance.choice(list(parcels)), *ends)
        waiting[reporter.id].append(event)
        crew.world.clock.advance(timedelta(minutes=5))
        if chance.random() < 0.6:
            sender = chance.choice(units)
            if waiting[sender.id]:
                crew.send(sender, *waiting[sender.id])
                waiting[sender.id].clear()
    for unit in units:
        crew.send(unit, *waiting[unit.id])
    moved = 0
    for parcel, holder in parcels.items():
        for _, giver, taker in crew.chain(parcel):
            assert giver == holder
            holder, moved = taker, moved + 1
        assert crew.world.holder_of(parcel)[2] == holder
    assert moved > 5
    applied = crew.world.rows(
        "SELECT count(*) FROM device_event_outcome WHERE applied_at IS NOT NULL"
        " AND movement IS NOT NULL"
    )
    assert applied[0]["count"] == moved


def test_two_devices_claim_one_parcel(crew):
    phone, first, second = crew.phone(), crew.desk(), crew.desk()
    parcel = crew.parcel(phone.holder)
    crew.send(first, crew.move(first, parcel, phone, first))
    claim = crew.move(second, parcel, phone, second)
    assert crew.outcomes(crew.send(second, claim)) == [("PENDING", "WAITING_FOR_HOLDER")]
    crew.world.clock.advance(timedelta(hours=49))
    assert crew.world.run_job("recheck_pending") == 1
    (conflict,) = crew.exceptions(kind="not_holder")
    assert (str(conflict["parcel_id"]), str(conflict["device_id"])) == (parcel, second.id)
    assert crew.world.holder_of(parcel)[2] == first.holder.id


def test_conflict_keeps_both_events_and_holder(crew):
    phone, other, desk = crew.phone(), crew.phone(), crew.desk()
    parcel = crew.parcel(phone.holder)
    crew.send(phone, crew.move(phone, parcel, phone, desk))
    told = crew.send(other, crew.move(other, parcel, phone, desk))
    assert crew.outcomes(told) == [("CONFLICT", "WRONG_DEVICE")]
    kept = crew.world.rows("SELECT raw FROM device_event")
    assert len(kept) == 2
    assert crew.chain(parcel) == [("TRANSFER", phone.holder.id, desk.holder.id)]


def test_gap_waits_then_applies(crew):
    phone, desk = crew.phone(), crew.desk()
    first, second, third = [
        crew.move(phone, crew.parcel(phone.holder), phone, desk) for _ in range(3)
    ]
    early = crew.send(phone, first, third)
    assert crew.outcomes(early) == [("APPLIED", None), ("RECEIVED", None)]
    assert early["acknowledged_through"] == 1
    assert crew.world.holder_of(third.payload["parcel_id"])[2] == phone.holder.id
    late = crew.send(phone, second)
    assert (late["acknowledged_through"], crew.outcomes(late)) == (3, [("APPLIED", None)])
    assert crew.world.holder_of(third.payload["parcel_id"])[2] == desk.holder.id


def test_poison_event_quarantined(crew):
    phone, desk = crew.phone(), crew.desk()
    good = [crew.move(phone, crew.parcel(phone.holder), phone, desk) for _ in range(2)]
    poison = crew.beat(phone, battery_pct="full")
    after = crew.move(phone, crew.parcel(phone.holder), phone, desk)
    answer = crew.send(phone, *good, poison, after)
    assert crew.outcomes(answer) == [
        ("APPLIED", None),
        ("APPLIED", None),
        ("QUARANTINED", "MALFORMED"),
        ("APPLIED", None),
    ]
    assert answer["acknowledged_through"] == 4
    assert len(crew.exceptions(kind="quarantined")) == 1


@pytest.mark.parametrize(
    "entry", [None, 7, "event", [], {}, {"sequence": 1}, {"v": 1, "payload": {"a": 1.5}}]
)
def test_an_entry_that_is_no_event_stops_nothing(crew, entry):
    phone, desk = crew.phone(), crew.desk()
    good = crew.move(phone, crew.parcel(phone.holder), phone, desk)
    batch = crew.batch(phone, good)
    batch["events"].append(entry)
    answer = crew.world.post(phone.id, batch).json()
    assert crew.outcomes(answer) == [("APPLIED", None), ("QUARANTINED", "MALFORMED")]
    assert crew.world.post(phone.id, batch).status_code == 200
    assert len(crew.exceptions(kind="quarantined")) == 1


def test_a_tampered_event_moves_nothing_and_marks_the_device(crew):
    phone, desk, thief = crew.phone(), crew.desk(), crew.desk()
    parcel = crew.parcel(phone.holder)
    event = crew.move(phone, parcel, phone, desk).to_wire()
    event["payload"] = {**event["payload"], "to_holder": thief.holder.to_wire()}
    assert crew.outcomes(crew.send(phone, event)) == [("QUARANTINED", "BAD_SIGNATURE")]
    assert crew.world.holder_of(parcel)[2] == phone.holder.id
    (device,) = crew.world.rows("SELECT flag_reason FROM device WHERE id = %s", UUID(phone.id))
    assert device["flag_reason"] == "BAD_SIGNATURE"


def test_a_wrong_chain_moves_nothing(crew):
    phone, desk = crew.phone(), crew.desk()
    parcel = crew.parcel(phone.holder)
    before, event = crew.beat(phone), crew.move(phone, parcel, phone, desk)
    broken = replace(event, prev_hash="1" * 64).signed_with(phone.device.signing_key)
    answer = crew.send(phone, before, broken)
    assert crew.outcomes(answer)[1] == ("QUARANTINED", "BROKEN_CHAIN")
    assert crew.world.holder_of(parcel)[2] == phone.holder.id


def test_a_cloned_phone_is_noticed_at_the_first_number_both_used(crew):
    phone, desk = crew.phone(), crew.desk()
    crew.send(phone, crew.beat(phone))
    clone = replace(phone, device=phone.device.twin(crew.entropy.child("clone")))
    real, copied = [crew.parcel(phone.holder) for _ in range(2)]
    crew.send(phone, crew.move(phone, real, phone, desk))
    answer = crew.send(clone, crew.move(clone, copied, phone, desk))
    assert (answer["conflict_at"], answer["acknowledged_through"]) == (2, 2)
    assert crew.outcomes(answer) == [("QUARANTINED", "SEQUENCE_REUSED")]
    assert crew.world.holder_of(copied)[2] == phone.holder.id
    assert crew.world.holder_of(real)[2] == desk.holder.id


def test_lost_phone_events_conflict(crew):
    phone, desk = crew.phone(), crew.desk()
    first, second = [crew.parcel(phone.holder) for _ in range(2)]
    crew.send(phone, crew.move(phone, first, phone, desk))
    crew.world.set_status(UUID(phone.id), "REVOKED")
    answer = crew.send(phone, crew.move(phone, second, phone, desk))
    assert answer["device_status"] == "REVOKED"
    assert crew.outcomes(answer) == [("CONFLICT", "REVOKED_DEVICE")]
    assert crew.world.holder_of(second)[2] == phone.holder.id
    assert len(crew.exceptions(kind="revoked_device")) == 1


@pytest.mark.parametrize("skew_hours", [-24 * 400, -3, 0])
def test_skewed_clock_same_outcome(crew, skew_hours):
    """The phone's clock is wrong, and the parcels still move in the order of its numbers."""
    phone, desk = crew.phone(), crew.desk()
    crew.world.clock.advance(timedelta(days=1))
    assert crew.outcomes(crew.send(phone, crew.beat(phone))) == [("APPLIED", None)]
    phone.device.clock.shift(skew_hours * 3_600_000)
    parcel = crew.parcel(phone.holder)
    answer = crew.send(
        phone, crew.move(phone, parcel, phone, desk), crew.move(phone, parcel, desk, phone)
    )
    assert crew.outcomes(answer) == [("APPLIED", None), ("APPLIED", None)]
    assert crew.world.holder_of(parcel)[2] == phone.holder.id


def test_a_device_moves_only_what_its_own_holder_gives_or_takes(crew):
    """A rider of another carrier, and a desk of another carrier, name two others."""
    phone, desk = crew.phone(), crew.desk()
    rival = crew.world.organisation(uuid4(), "carrier")
    parcel = crew.parcel(phone.holder)
    for stranger in (crew.phone(rival), crew.desk(organisation=rival)):
        answer = crew.send(stranger, crew.move(stranger, parcel, phone, desk))
        assert crew.outcomes(answer) == [("CONFLICT", "WRONG_DEVICE")]
    assert crew.world.holder_of(parcel)[2] == phone.holder.id


def test_an_event_can_arrive_before_its_parcel(crew):
    phone, desk = crew.phone(), crew.desk()
    parcel = str(uuid4())
    answer = crew.send(phone, crew.move(phone, parcel, phone, desk))
    assert crew.outcomes(answer) == [("PENDING", "UNKNOWN_PARCEL")]
    crew.world.parcel("IN_TRANSIT", phone.holder.to_rule(), parcel_id=UUID(parcel))
    crew.world.clock.advance(timedelta(hours=49))
    assert crew.world.run_job("recheck_pending") == 1
    assert crew.world.holder_of(parcel)[2] == desk.holder.id


class TestWhoMaySend:
    def refusals(self, crew, phone, batch):
        body = json.dumps(batch).encode()
        sign = crew.world.signers[phone.id]
        stranger = SigningKey.generate(crew.entropy).sign
        sync = request_message(Purpose.SYNC, body)
        yield {}
        yield {"Authorization": "Bearer " + "x" * 43}
        yield {"Device-Signature": ""}
        yield {"Device-Signature": "0" * 128}
        yield {"Device-Signature": stranger(sync)}
        yield {"Device-Signature": sign(body)}
        yield {"Device-Signature": sign(request_message(Purpose.PAIR, body))}
        yield {"Device-Signature": sign(request_message(Purpose.SYNC, body + b" "))}
        yield {"Device-Signature": sign(sync).upper()}

    def test_only_the_device_itself(self, crew, rows):
        phone = crew.phone()
        batch = crew.batch(phone, crew.beat(phone))
        body, answers = json.dumps(batch).encode(), set()
        for headers in self.refusals(crew, phone, batch):
            response = crew.world.client.post("/device-events", content=body, headers=headers)
            answers.add((response.status_code, response.json()["error"]["message"]))
        unknown = {**batch, "device_id": str(uuid4())}
        response = crew.world.post(unknown["device_id"], unknown, sign=crew.world.signers[phone.id])
        answers.add((response.status_code, response.json()["error"]["message"]))
        assert answers == {(401, "This request is not signed by a known device.")}
        assert rows("device_event") == 0

    def test_a_person_who_is_signed_in_is_not_a_device(self, crew):
        phone, person = crew.phone(), crew.world.person(member_of=OPERATOR)
        headers = {"Authorization": f"Bearer stub.{person}.{OPERATOR}.support"}
        batch = crew.batch(phone, crew.beat(phone))
        response = crew.world.client.post("/device-events", json=batch, headers=headers)
        assert response.status_code == 401

    def test_one_device_cannot_send_as_another(self, crew):
        phone, victim = crew.phone(), crew.phone()
        batch = crew.batch(victim, crew.beat(victim))
        response = crew.world.post(victim.id, batch, sign=crew.world.signers[phone.id])
        assert response.status_code == 401


@pytest.mark.parametrize(
    "change",
    [
        {"events": None},
        {"events": [None] * 101},
        {"batch_id": ""},
        {"sent_at_ms": "now"},
        {"sent_at_ms": -1},
    ],
)
def test_a_batch_without_its_envelope_is_refused(crew, change):
    phone = crew.phone()
    response = crew.world.post(phone.id, {**crew.batch(phone), **change})
    assert (response.status_code, response.json()["error"]["code"]) == (422, "bad_batch")


def test_an_empty_batch_says_the_device_is_alive(crew):
    phone = crew.phone()
    answer = crew.send(phone)
    assert (answer["acknowledged_through"], answer["conflict_at"]) == (0, None)
    seen = crew.world.rows("SELECT last_contact_at FROM device WHERE id = %s", UUID(phone.id))
    assert seen[0]["last_contact_at"] == crew.world.clock.now()


def test_a_busy_service_fails_the_batch_whole_and_loses_nothing(crew, monkeypatch):
    phone, desk = crew.phone(), crew.desk()
    parcel = crew.parcel(phone.holder)
    batch = crew.batch(phone, crew.move(phone, parcel, phone, desk))
    with monkeypatch.context() as busy:

        def unavailable(*_):
            raise Unavailable("busy")

        busy.setattr("app.partners.custody.ParcelsForCustody.lock", unavailable)
        response = crew.world.post(phone.id, batch)
        assert response.status_code == 503
        assert "acknowledged_through" not in response.text
    assert crew.world.holder_of(parcel)[2] == phone.holder.id
    assert crew.world.post(phone.id, batch).json()["acknowledged_through"] == 1
    assert crew.world.holder_of(parcel)[2] == desk.holder.id


def test_a_fault_of_ours_blames_nobody_and_is_tried_again(crew, monkeypatch, rows):
    phone, desk = crew.phone(), crew.desk()
    parcel = crew.parcel(phone.holder)
    event = crew.move(phone, parcel, phone, desk)
    with monkeypatch.context() as broken:
        broken.setattr("app.features.parcels.domain.parcel.Parcel.apply_custody", _breaks)
        answer = crew.send(phone, event, crew.beat(phone))
    assert crew.outcomes(answer) == [("RECEIVED", None), ("RECEIVED", None)]
    assert answer["acknowledged_through"] == 2
    assert (rows("custody_exception"), rows("custody_event")) == (0, 0)
    assert crew.world.run_job("judge_waiting") == 2
    assert crew.world.holder_of(parcel)[2] == desk.holder.id


def _breaks(*_):
    raise InvalidParcelDataError("broken")


def test_nothing_secret_is_logged(crew, capsys):
    configure_logging()
    phone, desk = crew.phone(), crew.desk()
    parcel = crew.parcel(phone.holder)
    paper = {"keyed_by": phone.holder.id, "paper_code": "73519428", "stated_at_ms": crew.now_ms()}
    event = crew.move(phone, parcel, phone, desk).to_wire()
    event["payload"] = {**event["payload"], **paper}
    batch = crew.batch(phone, event, {"paper_code": "73519428"})
    crew.world.post(phone.id, batch)
    crew.world.post(phone.id, batch, sign=lambda _: "ab" * 64)
    written = "".join(capsys.readouterr())
    assert "/device-events" in written
    for secret in ("73519428", event["signature"], "ab" * 64, phone.device.public_key.hex):
        assert secret not in written


def test_append_only_tables_refuse_update(crew, database):
    phone, desk = crew.phone(), crew.desk()
    crew.send(phone, crew.move(phone, crew.parcel(phone.holder), phone, desk))
    crew.send(phone, {"no": "event"})
    for table in ("device_event", "stray_event", "device_gap", "custody_event", "access_log"):
        for change in (f"UPDATE {table} SET id = id", f"DELETE FROM {table}"):  # noqa: S608
            with (
                psycopg.connect(database.app_url.replace("+psycopg", "")) as connection,
                pytest.raises(psycopg.errors.InsufficientPrivilege),
            ):
                connection.execute(change)
    with (
        database.cluster.connect_admin(database.name) as owner,
        pytest.raises(psycopg.errors.RestrictViolation),
    ):
        owner.execute("UPDATE device_event SET sequence = 9")


def test_a_revocation_and_a_batch_at_once_agree_on_the_point(crew):
    """Whichever comes first, no number after the revocation point has moved a parcel."""
    phone, desk = crew.phone(), crew.desk()
    events = [crew.move(phone, crew.parcel(phone.holder), phone, desk) for _ in range(4)]
    batch = crew.batch(phone, *events)
    with ThreadPoolExecutor(2) as pool:
        sent = pool.submit(crew.world.post, phone.id, batch)
        revoked = pool.submit(crew.world.set_status, UUID(phone.id), "REVOKED")
        revoked.result()
        assert sent.result().status_code == 200
    (device,) = crew.world.rows(
        "SELECT revoked_at_sequence FROM device WHERE id = %s", UUID(phone.id)
    )
    applied = crew.world.rows(
        "SELECT sequence FROM device_event JOIN device_event_outcome ON device_event_id = id"
        " WHERE applied_state = 'applied'"
    )
    point = device["revoked_at_sequence"]
    assert sorted(row["sequence"] for row in applied) == list(range(1, point + 1))
