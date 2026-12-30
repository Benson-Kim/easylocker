"""Who holds the code of a grant. The other side checks it, so the two are never the same party."""

from collections.abc import Mapping
from dataclasses import dataclass
from enum import Enum
from types import MappingProxyType
from uuid import UUID

from app.features.access_grants.domain.errors import InvalidGrantError
from app.features.access_grants.domain.grant import GrantPurpose, GrantScope


class HolderKind(str, Enum):
    """The id is the seller's organisation, the parcel for its recipient, the rider or
    technician's user, or the location."""

    SELLER = "seller"
    RECIPIENT = "recipient"
    RIDER = "rider"
    LOCATION = "location"
    TECHNICIAN = "technician"


HELD_BY: Mapping[GrantPurpose, frozenset[HolderKind]] = MappingProxyType(
    {
        GrantPurpose.COLLECT: frozenset({HolderKind.SELLER}),
        GrantPurpose.RETURN: frozenset({HolderKind.SELLER}),
        GrantPurpose.HANDOVER: frozenset({HolderKind.RECIPIENT}),
        GrantPurpose.DEPOSIT: frozenset({HolderKind.RIDER}),
        GrantPurpose.TRANSFER: frozenset({HolderKind.RIDER, HolderKind.LOCATION}),
        GrantPurpose.SERVICE: frozenset({HolderKind.TECHNICIAN}),
    }
)


@dataclass(frozen=True)
class CodeHolder:
    kind: HolderKind
    id: UUID

    def require_fit(self, scope: GrantScope) -> None:
        if self.kind not in HELD_BY[scope.purpose]:
            raise InvalidGrantError("this party never holds a code for this purpose")
        if scope.purpose is GrantPurpose.HANDOVER and self.id != scope.parcel_id:
            raise InvalidGrantError("the code belongs to the recipient of another parcel")
        if scope.purpose is GrantPurpose.DEPOSIT and self.id != scope.bound_rider_id:
            raise InvalidGrantError("a deposit code belongs to the rider it is bound to")
