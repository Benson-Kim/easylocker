"""What the provider's list and our own records say about each other, one day at a time."""

from dataclasses import dataclass
from datetime import date, datetime, timedelta
from enum import Enum
from uuid import UUID
from zoneinfo import ZoneInfo

from app.features.payments.domain.errors import PaymentError

ZONE = ZoneInfo("Africa/Nairobi")
"""Whose midnight ends a day and a month."""
LINES_COME_LATE = timedelta(hours=3)
"""A reading of the list that is this much younger than the day has all of it."""
LIST_REACHES_BACK = timedelta(hours=47)


class Difference(str, Enum):
    """In the order in which a person should look."""

    REFUND_BY_HAND = "refund_by_hand"
    """Somebody wrote down that they returned it. The list never has money that went out, so only a
    second pair of eyes can tell."""
    PAYOUT_BY_HAND = "payout_by_hand"
    """The same for what a claim decided."""
    GONE_WITHOUT_US = "gone_without_us"
    """The portal says that money went out, and nobody wrote it down here."""
    ONLY_OURS = "only_ours"
    OTHER_AMOUNT = "other_amount"
    CAME_WITHOUT_US = "came_without_us"
    """The portal says that money came in, and M-Pesa's list never had it."""
    ONLY_THEIRS = "only_theirs"


class Finding(str, Enum):
    EXPLAINED = "explained"
    WRONG = "wrong"
    """It stays open, so that nobody forgets it."""


class NotForThisPersonError(PaymentError):
    code = "not_for_this_person"


class SettledElsewhereError(PaymentError):
    code = "settled_elsewhere"


class AnsweredError(PaymentError):
    code = "answered"


@dataclass
class OpenDifference:
    id: UUID
    kind: Difference
    bill_id: UUID | None
    recorded_by: UUID | None
    closed_at: datetime | None
    finding: Finding | None = None
    found_by: UUID | None = None
    found_at: datetime | None = None

    def look(self, finding: Finding, person: UUID, now: datetime) -> None:
        """Whoever wrote a return down does not check it themselves."""
        if self.closed_at is not None:
            raise AnsweredError("somebody settled this before")
        if self.kind is Difference.ONLY_THEIRS:
            raise SettledElsewhereError("this money needs an owner, or it goes back")
        if person == self.recorded_by:
            raise NotForThisPersonError("somebody else has to look at it")
        self.finding, self.found_by, self.found_at = finding, person, now
        self.closed_at = now if finding is Finding.EXPLAINED else None


def day_of(moment: datetime) -> date:
    return moment.astimezone(ZONE).date()


def begins(day: date) -> datetime:
    return datetime(day.year, day.month, day.day, tzinfo=ZONE)


def month_after(first: date) -> date:
    return date(first.year + first.month // 12, first.month % 12 + 1, 1)
