from collections.abc import Collection, Sequence
from dataclasses import dataclass, field
from datetime import datetime
from typing import Literal, Protocol
from uuid import UUID

from app.features.number_changes.domain.change import NumberChange
from app.shared.scope import Scope


class NumberChanges(Protocol):
    def add(self, change: NumberChange) -> None:
        """Raises Conflict with code change_open when there is one for the parcel already."""

    def find(self, change_id: UUID) -> NumberChange | None:
        """Without a lock, to learn which parcel to hold first."""

    def lock(self, change_id: UUID) -> NumberChange | None: ...

    def lock_open(self, parcel_id: UUID) -> NumberChange | None: ...

    def corrected_alone_since(self, parcel_id: UUID, moment: datetime) -> Sequence[NumberChange]:
        """What the seller corrected without anybody from then on, the oldest first."""

    def save(self, change: NumberChange, expected_version: int) -> None: ...


@dataclass(frozen=True)
class ChangingParcel:
    """`may_change` is false once it ended, goes back, or is out with a rider."""

    id: UUID
    seller_id: UUID
    phone: str = field(repr=False)
    is_with_the_seller: bool
    may_change: bool
    is_over: bool
    was_delivered: bool = False


class Parcels(Protocol):
    def hold(self, scope: Scope, parcel_id: UUID) -> ChangingParcel | None:
        """Under its lock until the transaction ends."""

    def change_phone(self, parcel_id: UUID, phone: str) -> None:
        """It is held. The history says when, and not which."""


class People(Protocol):
    def has_part_in(self, phone: str, seller_id: UUID) -> bool:
        """Whether the number is that of somebody who works for us, carries parcels, stands in a
        shop, or works for this seller."""

    def phones_of(self, people: Collection[UUID]) -> Collection[str]: ...


class TwoPeople(Protocol):
    def agreed(self, change_id: UUID, approval_id: UUID) -> tuple[UUID, UUID]:
        """Spends their approval. Raises Conflict when there is none."""


class Codes(Protocol):
    def follow(self, parcel_id: UUID) -> None:
        """Takes back or makes the codes that the parcel needs as it is now, in this
        transaction."""


Heard = Literal["reached", "not_reached", "on_its_way"]


class EarlierPhone(Protocol):
    def heard(self, change_id: UUID) -> Heard:
        """What became of the message to the number the parcel had."""


class Waits(Protocol):
    def until(self, now: datetime) -> datetime:
        """When a change that starts now takes effect."""
