from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True)
class GrantIssued:
    grant_id: UUID


@dataclass(frozen=True)
class GrantConsumed:
    grant_id: UUID
    handover_id: UUID


@dataclass(frozen=True)
class GrantRevoked:
    grant_id: UUID


@dataclass(frozen=True)
class GrantLocked:
    grant_id: UUID


@dataclass(frozen=True)
class DeviceRevocationDue:
    grant_id: UUID
    device_id: UUID


@dataclass(frozen=True)
class KnownRiskUse:
    """A device accepted a code after the server had revoked it, inside the offline cap."""

    grant_id: UUID
    handover_id: UUID


GrantEvent = (
    GrantIssued | GrantConsumed | GrantRevoked | GrantLocked | DeviceRevocationDue | KnownRiskUse
)
