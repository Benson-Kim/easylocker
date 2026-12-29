"""A code sent to the recipient's phone, to be typed on the page. It opens nothing at a counter."""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from uuid import UUID

WORKS_FOR = timedelta(minutes=10)
MOST_WRONG = 5
NOT_AGAIN_WITHIN = timedelta(minutes=1)
MOST_IN_AN_HOUR = 500
AN_HOUR = timedelta(hours=1)
KEPT_FOR = timedelta(days=1)


class Wish(str, Enum):
    """What they want to do. The text names it, so that nobody types it for a caller."""

    OTHER_COLLECTOR = "other_collector"
    OTHER_PLACE = "other_place"
    REFUSE = "refuse"
    SEE = "see"


@dataclass
class PhoneCheck:
    """Whoever asked is the only one who can answer: the visit it was asked from, or whoever holds
    the token when they had no visit yet. Without a parcel nobody is sent anything, and whoever
    asked is not told."""

    id: UUID
    parcel_id: UUID | None
    visit_id: UUID | None
    token_hash: bytes | None = field(repr=False)
    wish: Wish
    wrong_tries: int
    expires_at: datetime
    used_at: datetime | None
    created_at: datetime
    updated_at: datetime
    sent_at: datetime | None = None
    was_held: bool = False
    """Too many were sent to everybody together."""
    language: str | None = None
    """Of the page it was asked from, because they read the two together."""

    def is_live(self, now: datetime, corrected_at: datetime | None) -> bool:
        if self.used_at is not None or self.wrong_tries >= MOST_WRONG or now >= self.expires_at:
            return False
        return corrected_at is None or self.created_at >= corrected_at

    def was_wrong(self, now: datetime) -> None:
        self.wrong_tries += 1
        self.updated_at = now

    def was_right(self, now: datetime) -> None:
        self.used_at = self.updated_at = now
