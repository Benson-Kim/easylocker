"""Plays the simulator's scenarios, and the field app's recorded logs, through the real endpoint.

The outcomes expected are the reference server's. Where docs/domain/custody.md or the parcel's own
rules say something else, the difference is written down in DIFFERENCES, with the reason.
"""

import json
from collections.abc import Iterable, Iterator, Mapping
from pathlib import Path
from typing import Any
from uuid import UUID

import pytest
from devdb.clock import FrozenClock
from devdb.cluster import Cluster
from devdb.custody import OPERATOR, DeviceWorld, custody_world, grant_from
from devdb.fixtures import Database

from app.features.devices.domain import DeviceKind
from app.features.parcels.domain.values import Destination
from device_sim.device import DeviceIdentity
from device_sim.entropy import SeededEntropy
from device_sim.payloads import HolderRef
from device_sim.scenarios import SCENARIOS
from device_sim.signing import SigningKey
from device_sim.stage import Stage, Unit
from device_sim.wire import DeviceEvent
from easylocker_rules import Holder, PublicKey

FIXTURES = Path(__file__).parents[4] / "field" / "fixtures"
STATES = {
    "received": "RECEIVED",
    "applied": "APPLY",
    "duplicate": "DUPLICATE",
    "pending": "PENDING",
    "conflict": "CONFLICT",
    "quarantined": "QUARANTINED",
}
Lines = list[dict[str, Any]]


def real_operations(stage: Stage, name: str) -> Unit:
    """The simulator calls the platform "platform". Here it is an organisation with an id."""
    holder = HolderRef(kind="OPERATOR", id=str(OPERATOR))
    identity = DeviceIdentity(stage._ids.uuid(), "operations")
    return Unit(name, *stage._pair(name, identity), holder)


class Replay:
    def __init__(self, world: DeviceWorld, lines: Lines, keys: Mapping[str, SigningKey]) -> None:
        self.world, self.lines, self.keys = world, lines, keys
        self.arrived: dict[str, list[tuple[str, str | None]]] = {}
        self.problems: list[str] = []

    def play(self) -> list[str]:
        for line in self.lines:
            step = getattr(self, f"_{line['type']}", None)
            if step:
                if "at_ms" in line:
                    self.world.at(line["at_ms"])
                step(line)
        return self.problems

    def _differs(self, what: str, wanted: Any, got: Any) -> None:
        if wanted != got:
            self.problems.append(f"{what}: {_text(wanted)} became {_text(got)}")

    def _device(self, line: Any) -> None:
        kind = DeviceKind(line["kind"])
        device_id, key = line["device_id"], line["key"]
        signer = self.keys[device_id]
        assert signer.public.hex == key["public_key"]
        location = UUID(line["location_id"]) if line["location_id"] else None
        self.world.device(
            UUID(device_id),
            kind,
            PublicKey.from_hex(key["alg"], key["public_key"]),
            signer.sign,
            rider=UUID(line["rider_id"]) if line["rider_id"] else None,
            location=location,
            **({"organisation": OPERATOR} if kind is DeviceKind.OPERATIONS else {}),
        )
        for compartment in line["compartment_ids"]:
            self.world.partners.compartments.sites[compartment] = line["location_id"]

    def _parcel(self, line: Any) -> None:
        holder = Holder(line["holder"]["kind"], line["holder"]["id"])
        if line["state"] == "DELIVERED":
            holder = Holder("RECIPIENT", line["parcel_id"])
        end, destination = line["destination"], None
        if end and end["kind"] == "LOCATION":
            is_locker = end["id"] in self.world.partners.compartments.sites.values()
            destination = Destination("LOCKER" if is_locker else "POINT", location_id=end["id"])
        elif end and end["kind"] == "COMPARTMENT":
            site = self.world.partners.compartments.sites[end["id"]]
            destination = Destination("LOCKER", location_id=site)
        elif line["state"] == "AT_POINT":
            destination = Destination("POINT", location_id=holder.id)
        self.world.parcel(
            line["state"],
            holder,
            parcel_id=UUID(line["parcel_id"]),
            seller=self._seller_of(line["parcel_id"]),
            destination=destination,
            legs={leg["leg_id"]: leg["kind"] for leg in line["legs"]},
        )
        self.world.partners.papers.printed.add(
            (line["paper_code"], line["planned_handover_id"], line["parcel_id"])
        )

    def _seller_of(self, parcel_id: str) -> UUID | None:
        for payload in _movements(self.lines):
            for end in (payload["from_holder"], payload["to_holder"]):
                if payload["parcel_id"] == parcel_id and end["kind"] == "SELLER":
                    return UUID(end["id"])
        return None

    def _grant(self, line: Any) -> None:
        self.world.partners.grants.issue(grant_from(line))

    def _grant_revoked(self, line: Any) -> None:
        self.world.partners.grants.revoke(line["grant_id"])

    def _device_status(self, line: Any) -> None:
        self.world.set_status(UUID(line["device_id"]), line["status"], line["revoked_at_sequence"])

    def _gap_closed(self, line: Any) -> None:
        self.world.close_gap(line["device_id"], line["missing"][0], line["missing"][-1])

    def _pending_window_closed(self, line: Any) -> None:
        self.world.run_job("recheck_pending")

    def _batch(self, line: Any) -> None:
        batch, wanted = line["batch"], line["expected_ack"]
        for payload in _movements([line]):
            for person in payload.get("approver_ids", ()):
                self.world.person(UUID(person), member_of=OPERATOR)
        response = self.world.post(batch["device_id"], batch)
        assert response.status_code == 200, response.text
        got = response.json()
        self._differs("answer", wanted, {name: got[name] for name in wanted})
        for event, result in zip(batch["events"], got["results"], strict=True):
            refused = result["outcome"] in ("CONFLICT", "QUARANTINED")
            outcome = result["outcome"].replace("APPLIED", "APPLY")
            seen = self.arrived.setdefault(_hash_of(event), [])
            seen.append((outcome, result["reason"] if refused else None))

    def _expected_event(self, line: Any) -> None:
        what = f"{line['sequence']}"
        if "arrivals" in line:
            wanted = [(each["outcome"], each["reason"]) for each in line["arrivals"]]
            self._differs(f"{what} arrivals", wanted, self.arrived.get(line["event_hash"], []))
        found = self.world.rows(
            "SELECT o.*, e.raw FROM device_event e JOIN device_event_outcome o"
            " ON o.device_event_id = e.id WHERE e.device_id = %s AND e.event_hash = %s",
            UUID(line["device_id"]),
            bytes.fromhex(line["event_hash"]),
        )
        final = line["final"]
        if not found:
            if self._reviewed(final["reason"]) == 0:
                self.problems.append(f"{what}: {_text(_verdict(final))} was not kept")
            return
        row = found[0]
        reason = row["reason"] if row["applied_state"] in ("conflict", "quarantined") else None
        got = (STATES[row["applied_state"]], reason, tuple(sorted(row["flags"])))
        if got != _verdict(final):
            self._differs(what, _verdict(final), (*got, self._detail(row["device_event_id"])))
        if "confirmed" in line:
            confirmed = row["confirmed_at"] is not None
            self._differs(f"{what} confirmed", line["confirmed"], confirmed)

    def _reviewed(self, reason: str) -> int:
        """An entry that is unreadable, foreign or a second one under its number has no event of
        its own. It waits for a person instead, under the device that sent it."""
        senders = [UUID(line["device_id"]) for line in self.lines if line["type"] == "device"]
        found = self.world.rows(
            "SELECT count(*) FROM custody_exception"
            " WHERE kind = 'quarantined' AND device_id = ANY(%s) AND detail = %s",
            senders,
            reason,
        )
        return int(found[0]["count"])

    def _detail(self, event_id: UUID) -> str:
        """Which rule of the parcel refused, as support sees it."""
        found = self.world.rows(
            "SELECT detail FROM custody_exception WHERE %s = ANY(device_event_ids)", event_id
        )
        return "/".join(str(row["detail"]) for row in found)

    def _expected_parcel(self, line: Any) -> None:
        wanted = (line["state"], line["holder"]["kind"], line["holder"]["id"])
        got = self.world.holder_of(line["parcel_id"])
        if wanted != got:
            self._differs("parcel", wanted[:2], got[:2])


def _movements(lines: Iterable[Any]) -> Iterable[Any]:
    for line in lines:
        for event in line["batch"]["events"] if line["type"] == "batch" else ():
            payload = event.get("payload") if isinstance(event, dict) else None
            if isinstance(payload, dict) and isinstance(payload.get("to_holder"), dict):
                yield payload


def _hash_of(event: Any) -> str:
    return DeviceEvent.from_wire(event).hash


def _verdict(line: Any) -> tuple[Any, ...]:
    return line["outcome"], line["reason"], tuple(sorted(line["flags"]))


def _text(value: Any) -> str:
    if isinstance(value, tuple):
        return " ".join(_text(part) for part in value if part)
    return str(value)


def replay_world(cluster: Cluster, template: str, name: str) -> Iterator[DeviceWorld]:
    """One database for all recordings, which is quicker. No two of them share an id."""
    cluster.create_database(name, template=template)
    yield from custody_world(Database(cluster, name), FrozenClock())
    cluster.drop_database(name)


@pytest.fixture(scope="module")
def simulator_world(postgres_cluster, migrated_template):
    yield from replay_world(postgres_cluster, migrated_template, "simulator_replay")


@pytest.fixture(scope="module")
def field_world(postgres_cluster, migrated_template):
    yield from replay_world(postgres_cluster, migrated_template, "field_replay")


DIFFERENCES = {
    # The scenario leaves a delivered parcel with a rider, which cannot be stored here.
    "after-delivery": ["parcel: DELIVERED RIDER became DELIVERED RECIPIENT"],
}


@pytest.mark.parametrize("name", SCENARIOS)
def test_simulator_scenario(simulator_world, monkeypatch, name):
    monkeypatch.setattr(Stage, "operations", real_operations)
    run = SCENARIOS[name].run("1")
    lines = [json.loads(line) for line in run.json_lines()]
    entropy = SeededEntropy(run.stage.seed)
    keys = {
        line["device_id"]: SigningKey.generate(
            entropy.child(f"device/{line['name']}").child("signing-key"), line["key"]["alg"]
        )
        for line in lines
        if line["type"] == "device"
    }
    found = Replay(simulator_world, lines, keys).play()
    assert found == DIFFERENCES.get(name, [])


def seeds() -> dict[str, SigningKey]:
    kept = json.loads((FIXTURES / "seeds.json").read_text())
    return {
        device["device_id"]: SigningKey("ed25519", bytes.fromhex(device["signing_seed"]))
        for device in kept["devices"]
    }


NOT_ITS_RECIPIENT = "CONFLICT WRONG_STATE WrongParty"
"""These recordings give the recipient an id of its own. The holder RECIPIENT is the parcel's own
id, which the simulator uses by now, so the parcel refuses anyone else."""
REFUSED_ON_ARRIVAL = "{} arrivals: [('APPLY', None)] became [('CONFLICT', 'WRONG_STATE')]"

FIELD_DIFFERENCES = {
    "example-a-shop-offline": [
        REFUSED_ON_ARRIVAL.format(2),
        f"2: APPLY became {NOT_ITS_RECIPIENT}",
        "parcel: DELIVERED RECIPIENT became AT_POINT LOCATION",
    ],
    "example-d-one-code-twice": [
        REFUSED_ON_ARRIVAL.format(1),
        f"1: APPLY became {NOT_ITS_RECIPIENT}",
        "1 arrivals: [('CONFLICT', 'GRANT_REUSED')] became [('CONFLICT', 'WRONG_STATE')]",
        f"1: CONFLICT GRANT_REUSED became {NOT_ITS_RECIPIENT}",
        "parcel: DELIVERED RECIPIENT became AT_POINT LOCATION",
    ],
    "revoked-code-offline": [
        REFUSED_ON_ARRIVAL.format(1),
        f"1: APPLY KNOWN_RISK became {NOT_ITS_RECIPIENT}",
        "parcel: DELIVERED RECIPIENT became AT_POINT LOCATION",
    ],
}


@pytest.mark.parametrize("name", sorted(path.stem for path in FIXTURES.glob("*.jsonl")))
def test_field_app_recording(field_world, name):
    lines = [json.loads(line) for line in (FIXTURES / f"{name}.jsonl").read_text().splitlines()]
    found = Replay(field_world, lines, seeds()).play()
    assert found == FIELD_DIFFERENCES.get(name, [])
