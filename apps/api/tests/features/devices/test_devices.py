import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from uuid import UUID, uuid4

import pytest
from devdb.custody import CARRIER

from app.features.devices.domain import Purpose
from app.shared.logs import configure_logging
from device_sim.signing import SigningKey
from easylocker_rules import PublicKey

VECTORS = Path(__file__).parents[5] / "packages" / "rules" / "vectors" / "signed_event"


ON_HOLD = {"reason": "SAFETY", "note": "Seen riding without a helmet."}


def refusal(response):
    return response.status_code, response.json()["error"]["code"]


def beat(phones, device_id, key):
    """A batch without events, which only proves who sent it."""
    batch = {"batch_id": uuid4().hex, "device_id": device_id, "sent_at_ms": 1, "events": []}
    return phones.world.post(device_id, batch, sign=key.sign)


class TestPairing:
    @pytest.mark.parametrize("alg", ["ed25519", "p256"])
    def test_the_first_phone_of_a_person_works_at_once(self, phones, alg):
        key = phones.key(alg)
        response = phones.send(key)
        assert response.status_code == 201, response.text
        answer = response.json()
        assert set(answer) == {"deviceId", "platformKey", "verifierKey"}
        assert set(answer["platformKey"]) == {"alg", "publicKey"}
        PublicKey.from_hex(answer["platformKey"]["alg"], answer["platformKey"]["publicKey"])
        assert len(answer["verifierKey"]) == 64
        row = phones.row(answer["deviceId"])
        assert (row["status"], row["algorithm"]) == ("active", alg)
        assert (row["claimed_protection"], row["verified_protection"]) == ("STRONGBOX", None)
        assert beat(phones, answer["deviceId"], key).status_code == 200

    def test_a_repeat_returns_the_same_device(self, phones, rows):
        key = phones.key()
        first = phones.send(key, repeat_of="the-same-request-again").json()
        same_request = phones.send(key, repeat_of="the-same-request-again").json()
        lost_answer = phones.send(key).json()
        assert first == same_request == lost_answer
        assert rows("device") == 1

    def test_the_same_key_registered_many_times_at_once_is_one_device(self, phones, rows):
        key = phones.key()
        with ThreadPoolExecutor(6) as pool:
            answers = list(pool.map(lambda _: phones.send(key).json(), range(6)))
        assert len({answer["deviceId"] for answer in answers}) == 1
        assert rows("device") == 1

    def test_two_new_phones_at_once_give_one_active_phone(self, phones):
        keys = [phones.key(), phones.key()]
        with ThreadPoolExecutor(2) as pool:
            ids = list(pool.map(phones.pair, keys))
        assert sorted(phones.row(each)["status"] for each in ids) == ["active", "registered"]

    def test_a_new_key_never_lands_on_an_old_device(self, phones):
        first, second = phones.pair(phones.key()), phones.pair(phones.key())
        assert first != second
        assert phones.row(second)["status"] == "registered"

    def test_a_key_belongs_to_whoever_registered_it(self, phones):
        key = phones.key()
        phones.pair(key)
        other = phones.world.caller("rider", CARRIER)
        assert refusal(phones.send(key, by=other)) == (409, "key_taken")

    def test_the_request_is_signed_by_the_key_it_registers(self, phones, rows):
        key, other = phones.key(), phones.key()
        assert phones.send(key, sign=other.sign).status_code == 401
        assert phones.send(key, sign=lambda _: "0" * 128).status_code == 401
        assert phones.send(key, purpose=Purpose.SYNC).status_code == 401
        body = phones.request(key)
        assert phones.rider.send("POST", "/devices", body).status_code == 422
        assert rows("device") == 0

    @pytest.mark.parametrize("name", ["sign_ed25519", "sign_p256"])
    def test_a_published_test_key_is_refused(self, phones, rows, name):
        case = json.loads((VECTORS / f"{name}.json").read_text())["cases"][0]["input"]
        key = SigningKey(case["alg"], bytes.fromhex(case["private_key_hex"]))
        assert refusal(phones.send(key)) == (422, "published_key")
        assert rows("device") == 0

    def test_what_a_key_may_look_like(self, phones):
        key = phones.key()
        for bad in (
            {"alg": "ed25519", "publicKey": "00" * 65},
            {"alg": "p256", "publicKey": key.public.hex},
            {"alg": "p256", "publicKey": "04" + "11" * 64},
            {"alg": "none", "publicKey": key.public.hex},
            {"alg": "ed25519", "publicKey": key.public.hex.upper()},
        ):
            assert phones.send(key, change={"key": bad}).status_code == 422, bad

    def test_nobody_sets_what_the_server_decides(self, phones, rows):
        for extra in (
            {"status": "active"},
            {"verifiedProtection": "TEE"},
            {"organisationId": str(uuid4())},
            {"userId": str(uuid4())},
        ):
            assert phones.send(phones.key(), **extra).status_code == 422
        assert rows("device") == 0

    def test_a_rider_cannot_pair_a_locker_or_an_operations_device(self, phones):
        site = str(phones.world.location())
        for kind in ("locker_controller", "operations"):
            response = phones.send(phones.key("p256"), kind=kind, locationId=site)
            assert response.status_code == 403

    def test_a_desk_belongs_to_a_location_of_ones_own(self, phones):
        staff = phones.world.caller("point_staff", phones.world.organisation(uuid4(), "point_host"))
        own = phones.world.location(organisation=UUID(staff.organisation_id))
        other = phones.world.location()
        desk = phones.pair(phones.key(), by=staff, kind="desk", locationId=str(own))
        assert (phones.row(desk)["location_id"], phones.row(desk)["user_id"]) == (own, None)
        refused = phones.send(phones.key(), by=staff, kind="desk", locationId=str(other))
        assert refused.status_code == 404
        assert phones.send(phones.key(), by=staff, kind="desk").status_code == 422

    def test_nothing_secret_is_stored_or_logged(self, phones, capsys):
        configure_logging()
        key = phones.key()
        verifier = phones.send(key).json()["verifierKey"]
        assert "/devices" in (written := "".join(capsys.readouterr()))
        stored = str(
            phones.world.rows("SELECT row_to_json(a)::text AS row FROM audit_entry a")
            + phones.world.rows("SELECT row_to_json(i)::text AS row FROM idempotency_record i")
            + phones.world.rows("SELECT row_to_json(o)::text AS row FROM outbox o")
        )
        sealed = phones.world.rows("SELECT sealed_verifier FROM device")[0]["sealed_verifier"]
        assert bytes.fromhex(verifier) not in bytes(sealed)
        for secret in (verifier, key.public.hex):
            assert secret not in written
            assert secret not in stored


class TestSecondPerson:
    def test_a_further_phone_waits_for_someone_else(self, phones):
        phones.pair(phones.key())
        key = phones.key()
        second = phones.pair(key)
        manager = phones.world.caller("carrier_dispatcher", CARRIER, UUID(phones.rider.user_id))
        assert refusal(phones.step("approve", second, 1, by=manager)) == (403, "own_device")
        assert beat(phones, second, key).json()["device_status"] == "REGISTERED"
        approved = phones.step("approve", second, 1)
        assert (approved.status_code, approved.json()["status"]) == (200, "active")

    def test_a_rider_manages_nothing(self, phones):
        device = phones.pair(phones.key())
        for name in ("approve", "suspend", "reactivate", "revoke"):
            assert phones.step(name, device, 1, by=phones.rider).status_code == 403


class TestKeyLoss:
    @pytest.fixture
    def old(self, phones):
        key = phones.key()
        return phones.pair(key), key

    def test_the_old_device_works_until_the_replacement_is_approved(self, phones, old):
        device, old_key = old
        key = phones.key()
        new = phones.pair(key, replaces=phones.lost(device, old_key, last=4))
        assert (phones.row(new)["status"], phones.row(device)["status"]) == ("registered", "active")
        assert beat(phones, device, old_key).json()["device_status"] == "ACTIVE"
        assert phones.step("approve", new, 1).status_code == 200
        retired = phones.row(device)
        assert (retired["status"], retired["revocation_reason"]) == ("revoked", "KEY_LOST")
        assert retired["revoked_at_sequence"] == 0
        assert beat(phones, device, old_key).json()["device_status"] == "REVOKED"
        assert phones.world.deliver() == 1
        (alert,) = phones.world.rows("SELECT * FROM custody_exception")
        assert (alert["kind"], alert["first_missing"], alert["last_missing"]) == (
            "missing_events",
            1,
            4,
        )

    def test_the_person_who_lost_the_key_cannot_approve(self, phones, old):
        new = phones.pair(phones.key(), replaces=phones.lost(*old))
        manager = phones.world.caller("carrier_dispatcher", CARRIER, UUID(phones.rider.user_id))
        assert refusal(phones.step("approve", new, 1, by=manager)) == (403, "own_device")
        assert phones.row(old[0])["status"] == "active"

    def test_nobody_replaces_the_device_of_someone_else(self, phones, old):
        thief = phones.world.caller("rider", CARRIER)
        response = phones.send(phones.key(), by=thief, replaces=phones.lost(*old))
        assert refusal(response) == (404, "old_device_not_found")
        wrong = phones.send(phones.key(), replaces=phones.lost(old[0], phones.key()))
        assert refusal(wrong) == (404, "old_device_not_found")

    def test_two_replacements_approved_at_once_leave_one(self, phones, old):
        new = [phones.pair(phones.key(), replaces=phones.lost(*old)) for _ in range(2)]
        with ThreadPoolExecutor(2) as pool:
            answers = list(pool.map(lambda each: phones.step("approve", each, 1), new))
        assert sorted(answer.status_code for answer in answers) == [200, 409]
        assert sorted(phones.row(each)["status"] for each in new) == ["active", "registered"]

    def test_a_retired_key_cannot_come_back(self, phones, old):
        device, key = old
        assert phones.step("revoke", device, 1, reason="RETIRED").status_code == 200
        assert refusal(phones.send(key)) == (409, "key_retired")


class TestRegistry:
    def test_suspend_reactivate_revoke(self, phones):
        key = phones.key()
        device = phones.pair(key)
        assert phones.step("suspend", device, 1, **ON_HOLD).json()["status"] == "suspended"
        assert beat(phones, device, key).json()["device_status"] == "SUSPENDED"
        assert phones.step("suspend", device, 1, **ON_HOLD).status_code == 409
        assert phones.step("reactivate", device, 2).json()["status"] == "active"
        revoked = phones.step("revoke", device, 3, reason="REPORTED_LOST").json()
        assert (revoked["status"], revoked["revoked_at_sequence"]) == ("revoked", 0)
        assert phones.step("reactivate", device, 4).status_code == 409
        assert phones.step("suspend", device, 4, **ON_HOLD).status_code == 409

    def test_a_revocation_point_is_never_past_what_was_sent(self, phones):
        device = phones.pair(phones.key())
        response = phones.step("revoke", device, 1, reason="COMPROMISED", after_sequence=5)
        assert refusal(response) == (422, "unknown_sequence")

    def test_another_organisation_finds_nothing(self, phones):
        device = phones.pair(phones.key())
        rival = phones.world.caller(
            "carrier_dispatcher", phones.world.organisation(uuid4(), "carrier")
        )
        assert rival.get(f"/devices/{device}").status_code == 404
        assert rival.get("/devices").json()["items"] == []
        for name, more in (("approve", {}), ("suspend", ON_HOLD), ("reactivate", {})):
            assert phones.step(name, device, 1, by=rival, **more).status_code == 404
        assert phones.step("revoke", device, 1, by=rival, reason="RETIRED").status_code == 404
        assert phones.row(device)["status"] == "active"

    def test_the_list_is_paged_and_filtered(self, phones):
        active, waiting = phones.pair(phones.key()), phones.pair(phones.key())

        def found(**params):
            page = phones.dispatcher.get("/devices", params=params).json()
            return {item["id"] for item in page["items"]}

        assert found() == {active, waiting}
        assert found(status="registered") == {waiting}
        assert found(flagged=True) == set()
        assert found(silent_hours=1) == {active}
        first = phones.dispatcher.get("/devices", params={"limit": 1}).json()
        rest = phones.dispatcher.get(
            "/devices", params={"limit": 1, "cursor": first["next_cursor"]}
        ).json()
        assert {first["items"][0]["id"], rest["items"][0]["id"]} == {active, waiting}

    def test_a_view_shows_no_key(self, phones):
        key = phones.key()
        text = phones.dispatcher.get(f"/devices/{phones.pair(key)}").text
        assert key.public.hex not in text
        assert "verifier" not in text.lower()
