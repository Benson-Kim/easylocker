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
    """A device accepted a code the server had meanwhile revoked, replaced or locked.

    `replaced_by` still opens and must be retired.
    """

    grant_id: UUID
    handover_id: UUID
    replaced_by: UUID | None = None


GrantEvent = (
    GrantIssued | GrantConsumed | GrantRevoked | GrantLocked | DeviceRevocationDue | KnownRiskUse
)
