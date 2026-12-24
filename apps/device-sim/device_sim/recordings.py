"""The recordings the field app and the server test themselves with."""

import json
from collections.abc import Iterator

from device_sim.scenarios import SCENARIOS
from device_sim.stage import Stage

SEED = "1"
FIELD_APP = (
    "example-a-shop-offline",
    "example-d-one-code-twice",
    "phone-offline-all-day",
    "paper-after-heartbeat",
    "clock-set-back",
    "revoked-code-offline",
    "malformed-event",
    "log-tampered",
    "sequence-gap",
    "phone-cloned",
)


def field_app_files() -> Iterator[tuple[str, bytes]]:
    """File names and contents. The seeds let the app act as the devices in the recordings."""
    stages = []
    for name in FIELD_APP:
        run = SCENARIOS[name].run(SEED)
        if problems := run.stage.mismatches():
            raise ValueError(f"{name}: {'; '.join(problems)}")
        stages.append(run.stage)
        yield f"{name}.jsonl", b"".join(run.json_lines())
    yield "seeds.json", _seeds_of(stages)


def _seeds_of(stages: list[Stage]) -> bytes:
    devices = [
        {
            "device_id": device.device_id,
            "mac_seed": platform.verifier_key.hex(),
            "platform_seed": platform.signing_key.private_hex,
            "signing_seed": device.signing_key.private_hex,
        }
        for stage in stages
        for device, platform in stage.paired
    ]
    entries = [
        {
            "entry": [code.entry.code, code.entry.phone_suffix],
            "grant_id": code.record.grant_id,
        }
        for stage in stages
        for code in stage.issued
    ]
    return json.dumps({"devices": devices, "entries": entries}, indent=2).encode() + b"\n"
