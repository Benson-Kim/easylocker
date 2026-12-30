import json
from dataclasses import dataclass
from typing import Literal

from device_sim.encoding import JsonObject
from device_sim.wire import EventBatch

REQUEST_DOMAIN = "easylocker/device-request/v1"
SIGNATURE_HEADER = "Device-Signature"

Purpose = Literal["pair", "sync", "grants", "pay-to", "hand-on", "outcomes"]


def request_message(purpose: Purpose, body: bytes) -> bytes:
    """What a device signs to prove that a request is its own: the body exactly as it is sent."""
    return f"{REQUEST_DOMAIN}\n{purpose}\n".encode() + body


def request_body(batch: JsonObject) -> bytes:
    """Plain ASCII, so that a damaged event cannot make the whole request unreadable. A recorded
    batch gives the same bytes again."""
    return json.dumps(batch, sort_keys=True, separators=(",", ":")).encode("ascii")


@dataclass(frozen=True)
class SyncRequest:
    """A batch on its way, with the signature that goes in the Device-Signature header."""

    batch: EventBatch
    signature: str

    @property
    def body(self) -> bytes:
        return request_body(self.batch.to_wire())

    @property
    def message(self) -> bytes:
        return request_message("sync", self.body)
