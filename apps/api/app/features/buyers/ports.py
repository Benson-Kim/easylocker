from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal
from typing import Literal, Protocol
from uuid import UUID

from app.features.buyers.domain.code_state import Code, LastMessage
from app.features.buyers.domain.story import Happening
from app.features.buyers.domain.visit import ParcelLink, Visit
from app.features.buyers.domain.waiting import Place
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


Payment = Literal["nothing", "to_pay", "said_paid", "settled"]


@dataclass(frozen=True)
class Door:
    area: str | None = field(repr=False)
    near: str = field(repr=False)


@dataclass(frozen=True)
class SeenParcel:
    """A parcel as other features know it, without anything that is not the recipient's business."""

    number: str
    seller: str
    contents: str
    status: ParcelState
    goes_back: bool
    is_in_doubt: bool
    is_code_locked: bool
    place: Place | None
    door: Door | None
    amount: Decimal
    currency: str
    payment: Payment
    sealed_goods: str | None
    deadline: datetime | None
    time_stands_still_since: datetime | None
    expected_on: date | None
    is_late: bool
    refusal_reason: str | None
    refusal_in_doubt: bool
    object_until: datetime | None
    news: Sequence[Happening]
    has_earlier_news: bool


class WhatBuyersSee(Protocol):
    """Of a parcel whose recipient was let in. A corrected phone belongs to another person."""

    def parcel(self, parcel_id: UUID) -> SeenParcel: ...

    def phone_corrected_at(self, parcel_id: UUID) -> datetime | None: ...

    def code(self, parcel_id: UUID) -> Code: ...

    def last_code_message(self, parcel_id: UUID, since: datetime) -> LastMessage | None: ...

    def no_message_leaves_since(self) -> datetime | None: ...


class CodesAgain(Protocol):
    def send_again(self, parcel_id: UUID, count: Callable[[], None]) -> None: ...


class Denials(Protocol):
    def deny(self, parcel_id: UUID) -> None:
        """They never refused it, so a person looks. Raises Conflict when nobody said they did."""


@dataclass
class Said:
    """What the recipient of a parcel did about it so far."""

    parcel_id: UUID
    accepted_at: datetime | None = None
    code_asked_at: datetime | None = None


class WhatTheySaid(Protocol):
    def of(self, parcel_id: UUID) -> Said: ...

    def lock(self, parcel_id: UUID) -> Said: ...

    def save(self, said: Said) -> None: ...
