import json
import os
import subprocess
import sys
from functools import cache
from typing import get_args

import pytest

from device_sim.audit import Defect
from device_sim.encoding import framed
from device_sim.messages import CommandReply, DeviceCommand, GrantBatch
from device_sim.payloads import CUSTODY_PAYLOADS
from device_sim.scenarios import SCENARIOS, ScenarioRun
from device_sim.signing import PublicKey
from device_sim.stage import APPLIED, Stage, conflict
from device_sim.wire import EventBatch
from easylocker_rules.custody import Outcome, Reason

DEFECTS = {
    "ack-lost": {Defect.REDELIVERED},
    "slow-network": {Defect.REDELIVERED},
    "batch-duplicated": {Defect.REDELIVERED},
    "batches-reordered": {Defect.OUT_OF_ORDER},
    "sequence-gap": {Defect.GAP},
    "clock-ahead": {Defect.CLOCK_AHEAD, Defect.CLOCK_WENT_BACK},
    "clock-ahead-heartbeat": {Defect.CLOCK_AHEAD, Defect.CLOCK_WENT_BACK},
    "clock-set-back": {Defect.CLOCK_WENT_BACK},
    "phone-cloned": {Defect.FORKED},
    "log-tampered": {Defect.BAD_SIGNATURE, Defect.BROKEN_CHAIN},
    "malformed-event": {Defect.MALFORMED},
    "event-lost-gap-closed": {Defect.OUT_OF_ORDER},
    "phone-restored": {Defect.FORKED, Defect.BROKEN_CHAIN},
    "foreign-event": {Defect.FOREIGN},
    "no-canonical-form": {Defect.MALFORMED, Defect.BAD_SIGNATURE},
    "door-ack-lost": {Defect.REDELIVERED},
}


@cache
def played(name: str) -> ScenarioRun:
    return SCENARIOS[name].run("tests")


@cache
def lines(name: str) -> list[dict]:
    return [json.loads(line) for line in played(name).json_lines()]


@pytest.fixture(params=sorted(SCENARIOS))
def name(request: pytest.FixtureRequest) -> str:
    return request.param


def test_declared_outcomes_match_the_custody_rule(name: str) -> None:
    assert played(name).stage.mismatches() == []


def test_a_scenario_shows_its_own_defects_and_no_others(name: str) -> None:
    assert played(name).stage.defects() == DEFECTS.get(name, set())


def test_batches_survive_the_wire(name: str) -> None:
    sent = [batch for _, batch in played(name).stage.received]
    read = [EventBatch.from_wire(line["batch"]) for line in lines(name) if line["type"] == "batch"]
    assert [batch.to_wire() for batch in read] == [
        json.loads(json.dumps(batch.to_wire())) for batch in sent
    ]
    assert [event.hash for batch in read for event in batch.events] == [
        event.hash for batch in sent for event in batch.events
    ]


def test_every_arrival_has_one_declared_outcome(name: str) -> None:
    arrivals = sum(len(line["batch"]["events"]) for line in lines(name) if line["type"] == "batch")
    declared = sum(
        len(line["arrivals"]) for line in lines(name) if line["type"] == "expected_event"
    )
    assert arrivals == declared > 0


def test_platform_messages_and_replies_are_signed(name: str) -> None:
    devices = {line["device_id"]: line for line in lines(name) if line["type"] == "device"}

    def accepts(key_name: str, domain: str, message: dict) -> bool:
        registered = devices[message["device_id"]][key_name]
        key = PublicKey(registered["alg"], bytes.fromhex(registered["public_key"]))
        body = {field: value for field, value in message.items() if field != "signature"}
        named = (message["alg"], message["key_id"]) == (key.alg, key.key_id)
        return named and key.verifies(framed(domain, body), message["signature"])

    for line in lines(name):
        if line["type"] == "grant_batch":
            assert accepts("platform_key", GrantBatch.DOMAIN, line["batch"])
        if line["type"] == "command":
            assert accepts("key", CommandReply.DOMAIN, line["reply"])
            refused_as_forged = line["reply"]["reason"] == "BAD_SIGNATURE"
            genuine = line["command"]["device_id"] == line["reply"]["device_id"] and accepts(
                "platform_key", DeviceCommand.DOMAIN, line["command"]
            )
            assert genuine is not refused_as_forged


def test_same_seed_gives_the_same_bytes(name: str) -> None:
    again = SCENARIOS[name].run("tests")
    assert b"".join(again.json_lines()) == b"".join(played(name).json_lines())


def test_another_seed_gives_other_ids(name: str) -> None:
    assert b"".join(SCENARIOS[name].run("other").json_lines()) != b"".join(
        played(name).json_lines()
    )


def test_output_does_not_depend_on_the_process() -> None:
    def output(hash_seed: str) -> bytes:
        return subprocess.run(
            [sys.executable, "-m", "device_sim", "run", "city-outage", "--seed", "7"],
            check=True,
            capture_output=True,
            env={**os.environ, "PYTHONHASHSEED": hash_seed},
        ).stdout

    assert output("1") == output("2") != b""


def test_all_worked_examples_and_chaos_rows_are_there() -> None:
    assert {s.example for s in SCENARIOS.values() if s.example} == set("ABCDEF")
    assert {row for s in SCENARIOS.values() for row in s.chaos_rows} == {
        *("C03", "C04", "C05", "C06", "C07", "C16", "C17"),
        *("C22", "C29", "C31", "C32", "C33", "C36", "C41"),
    }


def test_every_outcome_reason_and_custody_kind_of_the_rule_is_reached() -> None:
    declared = [
        verdict
        for name in SCENARIOS
        for line in lines(name)
        if line["type"] == "expected_event"
        for verdict in (*line["arrivals"], line["final"])
    ]
    kinds = {
        event["kind"]
        for name in SCENARIOS
        for line in lines(name)
        if line["type"] == "batch"
        for event in line["batch"]["events"]
    }
    assert {verdict["reason"] for verdict in declared} == {None, "GAP_CLOSED", *get_args(Reason)}
    assert {verdict["outcome"] for verdict in declared} == {"RECEIVED", *get_args(Outcome)}
    assert set(CUSTODY_PAYLOADS) <= kinds


def test_example_e_ends_at_the_numbers_in_the_document() -> None:
    revoked = [line for line in lines("example-e-lost-phone") if line["type"] == "device_status"]
    refused = [
        line["sequence"]
        for line in lines("example-e-lost-phone")
        if line["type"] == "expected_event" and line["final"]["reason"] == "REVOKED_DEVICE"
    ]
    assert revoked[0]["revoked_at_sequence"] == 210
    assert refused == list(range(211, 220))


@pytest.mark.parametrize(
    ("name", "replies"),
    [
        ("unlock-no-answer", [("ACKED", None), ("DOOR_REPORT", None)]),
        ("door-ack-lost", [("ACKED", None)]),
        (
            "unlock-attacks",
            [
                ("ACKED", None),
                ("REPEATED", None),
                ("DOOR_REPORT", None),
                *[("REFUSED", "BAD_SIGNATURE")] * 3,
                ("REFUSED", "EXPIRED"),
            ],
        ),
        ("mass-open", [("ACKED", None)] * 6 + [("REFUSED", "RATE_CAPPED")] * 6),
    ],
)
def test_locker_answers(name: str, replies: list[tuple[str, str | None]]) -> None:
    commands = [line["reply"] for line in lines(name) if line["type"] == "command"]
    assert [(reply["outcome"], reply["reason"]) for reply in commands] == replies


def test_attacks_open_no_door_beyond_the_genuine_command() -> None:
    opened = [
        event
        for _, batch in played("unlock-attacks").stage.received
        for event in batch.events
        if event.kind == "DOOR_OPENED"
    ]
    assert len(opened) == 1


def test_a_wrong_declaration_is_reported() -> None:
    stage = Stage("wrong")
    phone, shop = stage.phone("rider"), stage.location()
    parcel = stage.parcel("IN_TRANSIT", phone.holder)
    event = stage.move(phone, parcel, phone.holder, shop)
    stage.sync(phone)
    assert "without a declared outcome" in stage.mismatches()[0]
    stage.expect(event, conflict("BAD_TIME"))
    assert len(stage.mismatches()) == 2
    stage.expect(event, APPLIED)
    assert stage.mismatches()


def test_no_typed_code_is_ever_written(monkeypatch: pytest.MonkeyPatch) -> None:
    codes: list[str] = []
    issue = Stage.issue

    def spy(self, *args, **kwargs):
        issued = issue(self, *args, **kwargs)
        codes.append(issued.entry.code)
        return issued

    monkeypatch.setattr(Stage, "issue", spy)
    for scenario in SCENARIOS.values():
        codes.clear()
        for line in scenario.run("secrets").json_lines():
            texts = set(_texts(json.loads(line)))
            assert not texts & set(codes)


def _texts(value):
    if isinstance(value, dict):
        for item in value.values():
            yield from _texts(item)
    elif isinstance(value, list):
        for item in value:
            yield from _texts(item)
    else:
        yield str(value)
