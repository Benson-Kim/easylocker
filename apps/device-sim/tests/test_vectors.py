import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from device_sim.clock import WorldClock
from device_sim.device import DeviceIdentity
from device_sim.encoding import canonical_json, framed, read_json, sha256_hex
from device_sim.errors import NotCanonicalError, PublishedKeyError, UnreadableMessageError
from device_sim.reference_server import ReferenceServer
from device_sim.signing import PUBLISHED_TEST_KEY_IDS, PublicKey, SigningKey
from device_sim.wire import DeviceEvent

VECTOR_DIR = Path(__file__).resolve().parents[3] / "packages/rules/vectors/signed_event"


def canonical(data: dict[str, Any]) -> dict[str, Any]:
    try:
        text = canonical_json(read_json(data["json"]))
    except NotCanonicalError:
        return {"error": "INVALID_INPUT"}
    return {"canonical": text.decode(), "sha256": sha256_hex(text)}


def sign(data: dict[str, Any]) -> dict[str, Any]:
    key = SigningKey(data["alg"], bytes.fromhex(data["private_key_hex"]))
    event = DeviceEvent(**data["event"]).signed_with(key)
    return {
        "public_key": key.public.hex,
        "key_id": key.public.key_id,
        "signed_bytes_hex": framed(DeviceEvent.DOMAIN, event.body()).hex(),
        "hash": event.hash,
        "event": event.to_wire(),
    }


def read(data: dict[str, Any]) -> dict[str, Any]:
    key = PublicKey(data["alg"], bytes.fromhex(data["public_key"]))
    try:
        event = DeviceEvent.read(read_json(data["event_json"]))
    except (NotCanonicalError, UnreadableMessageError):
        return {"accepted": False, "reason": "MALFORMED", "hash": None}
    if not event.is_signed_by(key):
        return {"accepted": False, "reason": "BAD_SIGNATURE", "hash": None}
    return {"accepted": True, "reason": None, "hash": event.hash}


RUNNERS: dict[str, Callable[[dict[str, Any]], Any]] = {
    "canonical_json": canonical,
    "sign_event": sign,
    "read_event": read,
}
FILES = {path.name: json.loads(path.read_text()) for path in sorted(VECTOR_DIR.glob("*.json"))}


@pytest.mark.parametrize(
    ("rule", "case"),
    [
        pytest.param(content["rule"], case, id=f"{name}: {case['name']}")
        for name, content in FILES.items()
        for case in content["cases"]
    ],
)
def test_vector(rule: str, case: dict[str, Any]) -> None:
    assert RUNNERS[rule](case["input"]) == case["expected"]


def test_every_part_of_the_format_has_vectors_for_both_algorithms() -> None:
    assert {content["rule"] for content in FILES.values()} == set(RUNNERS)
    for name in ("sign_ed25519.json", "sign_p256.json"):
        assert FILES[name]["cases"]
    reasons = {
        (case["input"]["alg"], case["expected"]["reason"])
        for case in FILES["read_event.json"]["cases"]
    }
    assert reasons == {
        (alg, reason)
        for alg in ("ed25519", "p256")
        for reason in (None, "MALFORMED", "BAD_SIGNATURE")
    }


@pytest.mark.parametrize("name", ["sign_ed25519.json", "sign_p256.json"])
def test_a_published_key_is_paired_only_in_test_mode(name: str) -> None:
    case = FILES[name]["cases"][0]["input"]
    key = SigningKey(case["alg"], bytes.fromhex(case["private_key_hex"])).public
    device = DeviceIdentity("device-1", "field_phone").to_rule()
    clock = WorldClock(0)
    with pytest.raises(PublishedKeyError):
        ReferenceServer(clock).register_device(device, key)
    ReferenceServer(clock, test_mode=True).register_device(device, key)


def test_every_published_key_is_refused() -> None:
    published = {
        case["expected"]["key_id"]
        for content in FILES.values()
        if content["rule"] == "sign_event"
        for case in content["cases"]
    }
    assert published == PUBLISHED_TEST_KEY_IDS
