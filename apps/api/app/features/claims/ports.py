from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Protocol
from uuid import UUID

from app.features.claims.domain.claim import AtBooking, Claim, Clocks, Paid
from app.features.claims.domain.kinds import ClaimStep, Side


@dataclass(frozen=True)
class ClaimedParcel:
    """ended_at is when it left us or was given up, whatever way."""

    id: UUID
    seller_id: UUID
    tracking_number: str
    booked: AtBooking
    status: str
    is_with_us: bool
    was_with_us: bool
    ended_at: datetime | None
    last_record_at: datetime
    recipient_phone: str = field(repr=False)


@dataclass(frozen=True)
class Answering:
    kind: str | None
    id: UUID | None
    is_disputed: bool


class Claims(Protocol):
    def add(self, claim: Claim) -> bool:
        """False when somebody else opened one for the same parcel at this moment."""

    def lock(self, claim_id: UUID) -> Claim | None: ...

    def lock_for(self, parcel_id: UUID) -> Claim | None: ...

    def save(self, claim: Claim, expected_version: int) -> None: ...

    def note(
        self, claim: Claim, step: ClaimStep, by: UUID | None, text: str | None, side: Side | None
    ) -> None: ...

    def add_payment(self, claim: Claim, paid: Paid) -> None:
        """Raises Conflict with reference_used when it paid something else already."""

    def overdue(self, now: datetime, limit: int) -> Sequence[UUID]:
        """Each once for each time it is due."""

    def undecided_by_system(self, after: UUID | None, limit: int) -> Sequence[UUID]: ...


class Parcels(Protocol):
    def find(self, parcel_id: UUID, seller_id: UUID | None = None) -> ClaimedParcel | None:
        """Locked until the transaction ends. None for a parcel of another seller."""

    def give_up(self, parcel_id: UUID, claim_id: UUID, *, is_lost: bool) -> None:
        """Ends one that is still on its way. Harmless when it has ended. Raises Conflict when it
        is on hold."""

    def is_in_doubt(self, parcel_id: UUID) -> bool:
        """Whether it is on hold, was lost and seen again, or somebody objects to what our staff
        wrote down about it."""

    def seen_again(self, after: UUID | None, limit: int) -> Sequence[tuple[UUID, datetime]]:
        """Parcels that somebody recorded after they had ended, with the newest time, until a
        person settled it. In the order of their ids."""

    def without_record_since(
        self, moment: datetime, after: UUID | None, limit: int
    ) -> Sequence[UUID]:
        """On their way and not on hold, and they changed hands before that moment for the last
        time. In the order of their ids."""


class ParcelsShown(Protocol):
    """For who reads about claims. Takes no lock."""

    def numbers(self, parcel_ids: Collection[UUID]) -> Mapping[UUID, str]: ...

    def who_answers(self, parcel_id: UUID) -> Answering:
        """Who had it when it went wrong, by the record. Nobody while somebody objects to what our
        staff wrote down about it, so ask this before anybody is charged."""

    def is_in_doubt(self, parcel_id: UUID) -> bool: ...

    def last_record_at(self, parcel_id: UUID) -> datetime | None: ...

    def of_same_recipient(self, parcel_id: UUID, since: datetime) -> Collection[UUID]:
        """Other parcels to the same number, booked since."""


class ClaimRules(Protocol):
    def clocks(self, now: datetime) -> Clocks: ...

    def missing_after(self, now: datetime) -> timedelta: ...

    def sellers_may_tell_for(self, now: datetime) -> timedelta: ...

    def fresh_for(self, now: datetime) -> timedelta: ...


class Tellers(Protocol):
    def tell_administrators(self) -> None: ...

    def tell_who_decides(self) -> None: ...

    def tell_seller(self, seller_id: UUID) -> None: ...
