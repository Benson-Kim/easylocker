"""The stage on which the field app's own test runs against this server."""

import json
from datetime import datetime
from zoneinfo import ZoneInfo

import httpx2
import pytest
from devdb.stage import SERVER, STEPS, staged

from device_sim.entropy import SeededEntropy
from device_sim.requests import request_message
from device_sim.signing import SigningKey


@pytest.fixture
def stage(database):
    with staged(database) as addresses:
        yield addresses


def play(stage, name, **body):
    answer = httpx2.post(f"{stage[STEPS]}/{name}", json=body, timeout=60)
    assert answer.is_success, answer.text
    return answer.json()


def register_phone(server: str, token: str) -> None:
    key = SigningKey.generate(SeededEntropy("stage"))
    phone = {
        "key": {"alg": key.public.alg, "publicKey": key.public.hex},
        "claimedProtection": "TEE",
        "replaces": None,
        "kind": "field_phone",
        "locationId": None,
    }
    body = json.dumps(phone).encode()
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
        "Idempotency-Key": "three-of-this-test",
        "Device-Signature": key.sign(request_message("pair", body)),
    }
    answer = httpx2.post(f"{server}/devices", content=body, headers=headers)
    assert answer.is_success, answer.text


def test_both_addresses_are_of_this_machine_only_and_answer(stage) -> None:
    assert all(address.startswith("http://localhost:") for address in stage.values())
    assert httpx2.get(f"{stage[SERVER]}/health/live").is_success


def test_a_rider_signs_in_with_the_code_and_is_given_a_parcel(stage) -> None:
    number = play(stage, "phone")["phone"]
    server = stage[SERVER]
    key = {"Idempotency-Key": "one-of-this-test"}
    asked = httpx2.post(f"{server}/sign-in/code-requests", json={"phone": number}, headers=key)
    assert asked.is_success
    body = {"phone": number, "code": play(stage, "code")["code"]}
    key = {"Idempotency-Key": "two-of-this-test"}
    signed_in = httpx2.post(f"{server}/sign-in/code", json=body, headers=key)
    assert signed_in.is_success
    register_phone(server, signed_in.json()["token"])
    ready = play(stage, "ready")
    assert play(stage, "status", parcel=ready["parcel"])["tracking_number"] == ready["number"]
    assert play(stage, "visits", parcel=ready["parcel"])["items"] == []


def test_a_shop_is_there_with_a_parcel_on_its_way(stage) -> None:
    shop, coming = play(stage, "shop"), play(stage, "for_shop")
    assert coming["parcel"]
    assert [item["place"] for item in play(stage, "list", place="EXPECTED")["items"]]
    assert shop["place"]


def test_the_clock_moves_only_when_it_is_told_to(stage) -> None:
    before = play(stage, "now")["ms"]
    assert play(stage, "now")["ms"] == before
    play(stage, "advance", minutes=9)
    assert play(stage, "now")["ms"] == before + 9 * 60_000


def test_a_journey_starts_in_the_morning_and_a_morning_stays_as_it_is(stage) -> None:
    play(stage, "advance", minutes=11 * 60)
    play(stage, "morning")
    nine = play(stage, "now")["ms"]
    assert datetime.fromtimestamp(nine / 1000, ZoneInfo("Africa/Nairobi")).hour == 9
    play(stage, "advance", minutes=30)
    play(stage, "morning")
    assert play(stage, "now")["ms"] == nine + 30 * 60_000


def test_a_step_that_does_not_exist_or_goes_wrong_says_so(stage) -> None:
    def refused(name):
        return httpx2.post(f"{stage[STEPS]}/{name}", json={}, timeout=60)

    assert refused("nothing").status_code == 404
    early = refused("ready")
    assert early.status_code == 500
    assert "ask for `phone` first" in early.text
