from dataclasses import dataclass, field
from datetime import datetime
from typing import Protocol
from uuid import UUID

from app.features.buyers.domain.visit import ParcelLink, Visit
from app.shared.ports import AuditTrail
from app.shared.scope import Scope
from app.shared.secret import Secret
from easylocker_rules.custody import ParcelState

__all__ = ["AuditTrail"]


@dataclass(frozen=True)
class KnownParcel:
    """What the way in needs to know. Nothing of it is ever sent."""

    id: UUID
    number: Secret
    phone: Secret
    status: ParcelState
    changed_at: datetime = field(repr=False)


class Parcels(Protocol):
    def with_number(self, number: Secret) -> KnownParcel | None: ...

    def with_id(self, parcel_id: UUID, scope: Scope | None = None) -> KnownParcel | None:
        """Within the scope, when a seller asks for one of theirs."""


class Visits(Protocol):
    def add(self, visit: Visit) -> None: ...

    def save(self, visit: Visit) -> None: ...

    def with_token(self, token_hash: bytes) -> Visit | None: ...

    def end(self, visit: Visit) -> None: ...


class Links(Protocol):
    def add(self, link: ParcelLink) -> None: ...

    def save(self, link: ParcelLink) -> None: ...

    def with_token(self, token_hash: bytes) -> ParcelLink | None:
        """Locked until the transaction ends, so that only one press is the first."""


class Tokens(Protocol):
    def new(self) -> Secret: ...

    def hash(self, token: Secret) -> bytes: ...

    def mark(self, token: Secret, phone: Secret) -> bytes:
        """Only somebody who holds the token can tell which phone it was made for."""
