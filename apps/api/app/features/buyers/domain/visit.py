from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from uuid import UUID


class Standing(str, Enum):
    """How well a browser has shown whose parcel it is, weakest first. Even `owner` knows only the
    number and the digits, which a housemate, a rider or a shop may know too. Whether they hold the
    phone is `Visit.holds_the_phone`."""

    LINK = "link"
    READER = "reader"
    OWNER = "owner"


OWNER_FOR = timedelta(days=14)
LINK_FOR = timedelta(days=30)
KNOWN_AFTER_THE_END = timedelta(days=90)
"""A claim has to be paid within 90 days. Phone numbers are given out again after longer than that,
and the next person must not find the parcels of the last one."""


@dataclass
class Visit:
    """One browser looking at one parcel. It is not an account and leads to no other parcel."""

    id: UUID
    parcel_id: UUID
    token_hash: bytes = field(repr=False)
    phone_mark: bytes = field(repr=False)
    """Made from the token and the recipient's phone, so a corrected phone ends the visit."""
    standing: Standing
    expires_at: datetime
    created_at: datetime
    updated_at: datetime
    phone_checked_until: datetime | None = None
    """Until then they are known to hold the recipient's phone."""

    def is_live(self, now: datetime) -> bool:
        return now < self.expires_at

    def holds_the_phone(self, now: datetime) -> bool:
        return self.phone_checked_until is not None and now < self.phone_checked_until

    def phone_was_checked(self, now: datetime) -> None:
        """More than the digits, so it stands for them too."""
        self.prove(now)
        self.phone_checked_until = self.expires_at

    def prove(self, now: datetime) -> None:
        self.standing = Standing.OWNER
        self.expires_at = now + OWNER_FOR
        self.updated_at = now


@dataclass
class ParcelLink:
    """Made by the seller for the buyer. Whoever presses it first may read."""

    id: UUID
    parcel_id: UUID
    token_hash: bytes = field(repr=False)
    phone_mark: bytes = field(repr=False)
    expires_at: datetime
    opened_by: UUID | None
    created_at: datetime
    updated_at: datetime

    def is_live(self, now: datetime) -> bool:
        return now < self.expires_at

    def opened(self, visit_id: UUID, now: datetime) -> Standing:
        if self.opened_by is not None:
            return Standing.LINK
        self.opened_by = visit_id
        self.updated_at = now
        return Standing.READER
