"""An exact position is kept beside the signed record and deleted later. The record proves itself
before and after, and the position is nowhere else."""

import json
from datetime import timedelta
from hashlib import sha256
from uuid import uuid4

import pytest
from devdb.identity import done

from app.features.custody.domain.log import Entry
from app.features.custody.domain.positions import KeptPosition
from device_sim.payloads import Position
from device_sim.wire import EventBatch
from easylocker_rules import PublicKey, canonical_json, read_event

APPLIED = ("APPLIED", None)
GATE = Position(lat_e7=-12_676_543, lon_e7=368_108_765, accuracy_m=12)
EXACT = ("12676543", "368108765")
AREA = (-12_700_000, 368_100_000)
MINUTE = 60_000


@pytest.fixture
def ride(trip, query):
    return Ride(trip, query)


class Ride:
    def __init__(self, trip, query) -> None:
        self.trip, self.query, self.phone = trip, query, trip.rider

    def where(self, *, earlier):
        if earlier:
            return {"position": GATE}
        return {"position_hash": self.phone.device.keep_beside(GATE)}

    def take(self, *, earlier=False) -> str:
        parcel = self.trip.at_hub(self.trip.book_to_door())
        where = self.where(earlier=earlier)
        self.phone.take(parcel, self.trip.hub_desk.holder, distance_to_place_m=20, **where)
        return parcel

    def visit(self, parcel, *, earlier=False) -> None:
        where = self.where(earlier=earlier)
        if earlier:
            where = {"position": GATE.to_wire()}
        visit = {
            "id": str(uuid4()),
            "arrived_at_ms": self.trip.road.now_ms() - 9 * MINUTE,
            "waited_ms": 9 * MINUTE,
            "has_number": False,
            "calls": [],
            "left_because": None,
            "distance_to_place_m": None,
            "evidence_refs": [],
            **where,
        }
        fields = {"parcel_id": parcel, "leg_id": None, "reason": "NOT_ANSWERING", "visit": visit}
        self.phone.device.record_unchecked("ATTEMPT_FAILED", fields)

    def post(self, body: bytes):
        signature = self.phone.device.sign_request("sync", body)
        headers = {"Content-Type": "application/json", "Device-Signature": signature}
        client = self.trip.road.service.client
        return done(client.post("/device-events", content=body, headers=headers))

    def forget(self, days: int = 90) -> int:
        self.trip.clock.advance(timedelta(days=days))
        self.trip.sign_staff_in()
        return self.trip.road.run_job("custody.forget_positions")

    def tables_with_the_spot(self) -> set[str]:
        """Looks into every column of every table, also into bytes and numbers."""
        tables = self.query(
            "SELECT table_name FROM information_schema.tables WHERE table_schema = 'public'"
        )
        found = set()
        for (table,) in tables:
            for (row,) in self.query(f'SELECT to_jsonb(t)::text FROM "{table}" t'):  # noqa: S608
                spoken = row + "".join(_bytes_in(json.loads(row)))
                if any(digits in spoken for digits in EXACT):
                    found.add(table)
        return found

    def chain_holds(self) -> bool:
        """What somebody can check who has nothing but the stored events."""
        rows = self.query(
            "SELECT device_id::text, prev_hash, event_hash FROM device_event"
            " ORDER BY device_id, sequence"
        )
        last: dict[str, bytes] = {}
        for device, before, own in rows:
            if before != last.get(device, bytes(32)):
                return False
            last[device] = own
        return True

    def stored(self):
        """The rider's own events, with the hash they were kept under."""
        rows = self.query(
            "SELECT raw, event_hash, device_id::text FROM device_event ORDER BY sequence"
        )
        return [(raw, own) for raw, own, device in rows if device == self.phone.id]

    def entries(self) -> list[Entry]:
        """Each event put together again with what is still kept of it."""
        rows = self.query(
            "SELECT e.raw, e.event_hash, p.lat_e7, p.lon_e7, p.accuracy_m, e.device_id::text"
            " FROM device_event e"
            " LEFT JOIN event_position p ON p.device_event_id = e.id"
            " ORDER BY e.sequence"
        )
        return [
            Entry.stored(raw, own, KeptPosition(*spot) if spot[0] is not None else None)
            for raw, own, *spot, device in rows
            if device == self.phone.id
        ]

    def key(self) -> PublicKey:
        key = self.phone.device.public_key
        return PublicKey.from_hex(key.alg, key.hex)


def _bytes_in(value):
    if isinstance(value, dict):
        for item in value.values():
            yield from _bytes_in(item)
    elif isinstance(value, list):
        for item in value:
            yield from _bytes_in(item)
    elif isinstance(value, str) and value.startswith("\\x"):
        yield bytes.fromhex(value[2:]).decode(errors="replace")


@pytest.mark.parametrize("earlier", [False, True])
def test_the_spot_is_in_one_place_and_gone_after_ninety_days(ride, earlier) -> None:
    parcel = ride.take(earlier=earlier)
    assert ride.phone.sync() == [APPLIED]
    ride.visit(parcel, earlier=earlier)
    assert ride.phone.sync() == [APPLIED]
    assert ride.tables_with_the_spot() == {"event_position"}
    assert ride.query("SELECT count(*) FROM event_position") == [(2,)]

    assert ride.forget(89) == 0
    assert ride.forget(1) == 2

    assert ride.tables_with_the_spot() == set()
    assert ride.query("SELECT count(*) FROM event_position") == [(0,)]
    kept = ride.query("SELECT lat_e7, lon_e7, distance_m FROM custody_event WHERE lat_e7 <> 0")
    assert kept == [(*AREA, 20)]
    assert ride.chain_holds()


def test_the_record_still_proves_itself_when_the_spot_is_gone(ride) -> None:
    ride.visit(ride.take())
    ride.phone.sync()
    ride.forget()

    for raw, event_hash in ride.stored():
        event = read_event(json.loads(raw))
        assert event.is_signed_by(ride.key())
        assert bytes.fromhex(event.hash) == event_hash


def test_the_spot_can_be_proven_for_as_long_as_it_is_kept(ride) -> None:
    ride.take()
    ride.phone.sync()

    [(lat, lon, accuracy, salt)] = ride.query(
        "SELECT lat_e7, lon_e7, accuracy_m, salt FROM event_position"
    )
    body = {"lat_e7": lat, "lon_e7": lon, "accuracy_m": accuracy, "salt": salt.hex()}
    proof = sha256(b"easylocker/position/v1\n" + canonical_json(body)).hexdigest()
    signed = [read_event(json.loads(raw)).payload for raw, _ in ride.stored()]
    assert proof in [payload.get("position_hash") for payload in signed]


def test_a_record_of_the_last_release_proves_itself_until_its_spot_is_gone(ride) -> None:
    parcel = ride.take(earlier=True)
    ride.phone.sync()
    ride.visit(parcel, earlier=True)
    ride.phone.sync()

    for entry in ride.entries():
        assert entry.event.is_signed_by(ride.key())
        assert bytes.fromhex(entry.event.hash) == entry.event_hash
    ride.forget()

    unsure = [entry for entry in ride.entries() if not entry.event.is_signed_by(ride.key())]
    assert len(unsure) == 2
    assert ride.chain_holds()


@pytest.mark.parametrize("earlier", [False, True])
def test_the_distance_of_a_visit_is_measured_from_the_spot(ride, database, earlier) -> None:
    parcel = ride.take(earlier=earlier)
    with database.cluster.connect_admin(database.name) as connection:
        connection.execute("UPDATE address SET pin_latitude = -1.2676, pin_longitude = 36.8108")
    ride.phone.sync()
    ride.visit(parcel, earlier=earlier)
    ride.phone.sync()

    [visit] = done(ride.phone.person.get(f"/visits?parcel_id={parcel}"))["items"]
    assert 0 < visit["distance_m"] < 20
    assert (visit["accuracy_m"], visit["pay"]) == (12, "DUE")


def test_a_spot_that_is_not_the_signed_one_counts_as_missing(ride) -> None:
    ride.take()
    [batch] = ride.phone.device.batches()
    [spot] = batch.positions
    moved = {**spot, "lat_e7": spot["lat_e7"] + 1}
    odd = [moved, {"lat_e7": 1}, {**spot, "salt": "00"}, "near the gate", None]

    answer = ride.post(json.dumps({**batch.to_wire(), "positions": odd}).encode())

    assert [item["outcome"] for item in answer["results"]] == ["APPLIED"]
    assert ride.query("SELECT count(*) FROM event_position") == [(0,)]
    assert ride.query("SELECT count(*) FROM custody_event WHERE lat_e7 IS NOT NULL") == [(0,)]


def test_what_is_set_aside_loses_its_spot_at_once(ride) -> None:
    device, spot = ride.phone.device, GATE.to_wire()
    deep = [{"latitude": "-1.12676543", "lon": 368_108_765}]
    device.record_unchecked("ATTEMPT_FAILED", {"parcel_id": "p", "position": spot, "deep": deep})
    device.record_unchecked("HERE_I_AM", {"where": spot})
    assert ride.phone.sync() == [("QUARANTINED", "MALFORMED")] * 2

    assert ride.tables_with_the_spot() == set()
    assert "dropped" in ride.stored()[-1][0].decode()


def test_a_position_no_phone_has_is_malformed_and_no_forgery(ride) -> None:
    ride.visit(ride.take(earlier=True), earlier=True)
    sound = ride.phone.device.log.events[-1].payload
    wrong = {**sound["visit"], "position": {**GATE.to_wire(), "accuracy_m": -1}}
    ride.phone.device.record_unchecked("ATTEMPT_FAILED", {**sound, "visit": wrong})

    assert ride.phone.sync()[-1] == ("QUARANTINED", "MALFORMED")


def test_a_number_used_twice_keeps_no_second_spot(ride) -> None:
    ride.take(earlier=True)
    ride.phone.sync()
    device, taken = ride.phone.device, ride.phone.device.log.events[-1]
    wire = taken.to_wire()
    wire["payload"] = {**wire["payload"], "position": {**GATE.to_wire(), "accuracy_m": 99}}
    clash = type(taken).from_wire(wire).signed_with(device.signing_key)
    batch = EventBatch(uuid4().hex, ride.phone.id, ride.trip.road.now_ms(), (clash,))

    answer = ride.post(json.dumps(batch.to_wire()).encode())

    assert answer["results"][0]["outcome"] == "QUARANTINED"
    assert ride.query("SELECT count(*) FROM stray_event") == [(1,)]
    assert ride.tables_with_the_spot() == {"event_position"}
    ride.forget()
    assert ride.tables_with_the_spot() == set()


def test_sending_again_after_it_was_deleted_brings_nothing_back(ride) -> None:
    ride.take()
    ride.phone.sync()
    ride.forget()

    assert set(ride.phone.sync_all_again()) == {("DUPLICATE", None)}

    assert ride.tables_with_the_spot() == set()


def test_support_sees_the_spot_of_a_task_until_it_is_deleted(ride) -> None:
    trip, stranger = ride.trip, ride.trip.road.rider()
    parcel = trip.at_hub(trip.book_to_door())
    proof = stranger.device.keep_beside(GATE)
    stranger.give(parcel, trip.rider.holder, position_hash=proof)
    stranger.sync()
    trip.clock.advance(timedelta(hours=49))
    trip.sign_staff_in()
    trip.road.run_job("custody.recheck_pending")
    [item] = done(trip.support().get(f"/custody-exceptions?parcel_id={parcel}"))["items"]

    def event():
        [found] = done(trip.support().get(f"/custody-exceptions/{item['id']}"))["events"]
        return found

    assert event()["facts"]["position"] == GATE.to_wire()
    assert event()["position_is_gone"] is False
    ride.forget()
    assert "position" not in str(event()["facts"])
    assert event()["position_is_gone"] is True


def test_the_server_says_that_it_reads_the_hash(ride) -> None:
    ride.take()
    [batch] = ride.phone.device.batches()
    assert "position_hash" in ride.post(json.dumps(batch.to_wire()).encode())["accepts"]
