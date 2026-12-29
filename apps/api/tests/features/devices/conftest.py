import json
from collections.abc import Callable
from typing import Any
from uuid import UUID, uuid4

import pytest
from devdb.callers import Caller
from devdb.custody import CARRIER, DeviceWorld, custody_world

from app.features.devices.domain import Purpose, request_message
from device_sim.entropy import SeededEntropy
from device_sim.signing import SigningKey


@pytest.fixture
def world(database, clock):
    yield from custody_world(database, clock)


class Phones:
    """People who pair phones, the way the field app does."""

    def __init__(self, world: DeviceWorld) -> None:
        self.world = world
        self.entropy = SeededEntropy("pairing")
        works = {"member_of": CARRIER, "role": "rider", "kind": "carrier"}
        self.rider = world.caller("rider", CARRIER, world.person(**works))
        self.dispatcher = world.caller("carrier_dispatcher", CARRIER)

    def key(self, alg: str = "ed25519") -> SigningKey:
        return SigningKey.generate(self.entropy, alg)

    def request(self, key: SigningKey, **changes: Any) -> dict[str, Any]:
        return {
            "key": {"alg": key.public.alg, "publicKey": key.public.hex},
            "claimedProtection": "STRONGBOX",
            "replaces": None,
            **changes,
        }

    def send(
        self,
        key: SigningKey,
        *,
        by: Caller | None = None,
        repeat_of: str | None = None,
        sign: Callable[[bytes], str] | None = None,
        purpose: Purpose = Purpose.PAIR,
        change: dict[str, Any] | None = None,
        **changes: Any,
    ) -> Any:
        body = json.dumps({**self.request(key, **changes), **(change or {})}).encode()
        headers = {
            **(by or self.rider).headers,
            "Content-Type": "application/json",
            "Idempotency-Key": repeat_of or uuid4().hex,
            "Device-Signature": (sign or key.sign)(request_message(purpose, body)),
        }
        return self.world.client.post("/devices", content=body, headers=headers)

    def pair(self, key: SigningKey, **options: Any) -> str:
        response = self.send(key, **options)
        assert response.status_code == 201, response.text
        return str(response.json()["deviceId"])

    def lost(self, device_id: str, key: SigningKey, last: int | None = 0) -> dict[str, Any]:
        return {
            "deviceId": device_id,
            "keyId": key.public.key_id,
            "alg": key.public.alg,
            "reason": "KEY_LOST",
            "lastSequence": last,
        }

    def step(self, name: str, device_id: str, version: int, **body: Any) -> Any:
        by = body.pop("by", self.dispatcher)
        return by.send("POST", f"/devices/{device_id}/{name}", {"version": version, **body})

    def row(self, device_id: str) -> dict[str, Any]:
        return self.world.rows("SELECT * FROM device WHERE id = %s", UUID(device_id))[0]


@pytest.fixture
def phones(world) -> Phones:
    return Phones(world)
