"""The message that arms and revokes grants on one device, in the bytes both sides sign and check.
The format is fixed by `apps/device-sim/README.md`."""

import json
from dataclasses import dataclass, field
from typing import Any, Literal
from uuid import UUID

from app.features.access_grants.domain.errors import InvalidGrantError
from app.features.access_grants.domain.grant import AccessGrant
from easylocker_rules import Holder, credential_for

BATCH_DOMAIN = "easylocker/grant-batch/v1"
FORMAT_VERSION = 1
Algorithm = Literal["ed25519", "p256"]


@dataclass(frozen=True)
class HandOff:
    """The movement a device may record with the code. Both devices read the same handover id."""

    handover_id: UUID
    from_holder: Holder
    to_holder: Holder
    compartment_id: UUID | None = None

    def require_fit(self, grant: AccessGrant) -> None:
        """The device is told what the code is for, so a wrong pair of holders would be refused
        only after the parcel had changed hands."""
        credential = credential_for(self.from_holder.kind, self.to_holder.kind)
        if credential is None or credential.purpose != grant.scope.purpose.value.upper():
            raise InvalidGrantError("the code does not prove a movement between these holders")


@dataclass(frozen=True)
class ArmedRecord:
    grant: AccessGrant = field(repr=False)
    hand_off: HandOff
    verifier: str = field(repr=False)

    def to_wire(self) -> dict[str, Any]:
        scope, terms, hand_off = self.grant.scope, self.grant.sealed.terms, self.hand_off
        return {
            "grant_id": terms.grant_id,
            "verifier": self.verifier,
            "purpose": scope.purpose.value.upper(),
            "not_before_ms": terms.not_before_ms,
            "expires_at_ms": terms.expires_at_ms,
            "attempt_limit": terms.attempt_limit,
            "parcel_id": str(scope.parcel_id),
            "leg_id": _text(scope.leg_id),
            "handover_id": str(hand_off.handover_id),
            "from_holder": _holder(hand_off.from_holder),
            "to_holder": _holder(hand_off.to_holder),
            "compartment_id": _text(hand_off.compartment_id),
        }


@dataclass(frozen=True)
class GrantBatch:
    device_id: UUID
    sequence: int
    arm: tuple[ArmedRecord, ...]
    revoke: tuple[UUID, ...]

    def body(self, alg: Algorithm, key_id: str) -> dict[str, Any]:
        """In one order, so that a batch read back from storage has the bytes that were signed."""
        arm = [record.to_wire() for record in self.arm]
        return {
            "v": FORMAT_VERSION,
            "alg": alg,
            "key_id": key_id,
            "device_id": str(self.device_id),
            "batch_sequence": self.sequence,
            "arm": sorted(arm, key=lambda record: str(record["grant_id"])),
            "revoke": sorted(str(grant_id) for grant_id in self.revoke),
        }

    def signed_bytes(self, alg: Algorithm, key_id: str) -> bytes:
        text = json.dumps(
            self.body(alg, key_id), sort_keys=True, separators=(",", ":"), ensure_ascii=False
        )
        return f"{BATCH_DOMAIN}\n{text}".encode()


def _text(value: UUID | None) -> str | None:
    return str(value) if value else None


def _holder(holder: Holder) -> dict[str, str]:
    return {"kind": holder.kind, "id": holder.id}
