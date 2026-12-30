"""What somebody without an account says is wrong with their parcel, until it is answered."""

import re
import unicodedata
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any
from uuid import UUID, uuid4

from app.shared.errors import Conflict, Forbidden, StaleVersion, ValidationFailed


class CaseKind(str, Enum):
    NOT_RECEIVED = "not_received"
    WRONG_OR_EMPTY = "wrong_or_empty"
    DAMAGED = "damaged"
    NOT_ORDERED = "not_ordered"
    CANNOT_COLLECT = "cannot_collect"
    PAYMENT_QUERY = "payment_query"
    OTHER = "other"


class Trouble(str, Enum):
    SELLER_SAYS_NO = "seller_says_no"
    SELLER_IS_SILENT = "seller_is_silent"
    WRONG_TILL = "wrong_till"
    ASKED_FOR_MORE = "asked_for_more"


class CaseStatus(str, Enum):
    OPEN = "open"
    IN_PROGRESS = "in_progress"
    WAITING_ON_CUSTOMER = "waiting_on_customer"
    RESOLVED = "resolved"
    CLOSED = "closed"


class ClosedBecause(str, Enum):
    SETTLED = "settled"
    SILENT = "silent"
    ANOTHER_NUMBER = "another_number"
    """The parcel has another recipient by now, and they told us something themselves."""


class ProvedBy(str, Enum):
    """The digits are known to more people than the recipient."""

    DIGITS = "digits"
    PHONE = "phone"


class EntryKind(str, Enum):
    OPENED = "opened"
    ADDED = "added"
    OBJECTED = "objected"
    SETTLED = "settled"
    QUESTION = "question"
    ANSWER = "answer"


OURS = frozenset({EntryKind.QUESTION, EntryKind.ANSWER})
WITH_US = frozenset({CaseStatus.OPEN, CaseStatus.IN_PROGRESS})
ABOUT_THE_GOODS = frozenset(
    {CaseKind.NOT_RECEIVED, CaseKind.WRONG_OR_EMPTY, CaseKind.DAMAGED, CaseKind.NOT_ORDERED}
)
FOR_THE_SELLER_TO_ANSWER = frozenset({Trouble.SELLER_SAYS_NO, Trouble.SELLER_IS_SILENT})
MOST_PHOTOS_AT_ONCE = 3
MOST_PHOTOS = 12
MOST_ENTRIES = 60
LONGEST_WORDS = 1000

_TURNS_TEXT = frozenset("\u200e\u200f\u061c\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069")
_LINK = re.compile(
    r"https?:|www\.|\b[\w-]+\.(?:com|co|ke|net|org|io|me|info|link|ly|app|site|xyz)\b",
    re.IGNORECASE,
)


def plain(typed: str) -> str:
    """Without what nobody sees: marks that turn the text around, and control characters."""
    lines = typed.replace("\r\n", "\n").replace("\r", "\n")
    return "".join(
        mark
        for mark in lines
        if mark not in _TURNS_TEXT and (mark == "\n" or unicodedata.category(mark) != "Cc")
    ).strip()


def refuse_links_in(text: str) -> None:
    """Buyers are told that we never send one, so that they trust none."""
    if _LINK.search(text):
        raise ValidationFailed("Write it without a link.", code="link_in_text")


def is_for_the_seller(kind: str, trouble: str | None) -> bool:
    """Never when somebody was asked for more money: that may have been the seller."""
    return kind in ABOUT_THE_GOODS or trouble in FOR_THE_SELLER_TO_ANSWER


@dataclass(frozen=True)
class Told:
    kind: CaseKind
    words: str = field(repr=False)
    trouble: Trouble | None = None
    mpesa_number: str | None = field(default=None, repr=False)
    seller_may_see: bool = False

    def __post_init__(self) -> None:
        if (self.kind is CaseKind.PAYMENT_QUERY) is not (self.trouble is not None):
            raise ValidationFailed("Say what went wrong with the payment.", code="trouble_needed")
        if self.mpesa_number is not None and self.trouble is None:
            raise ValidationFailed("Only a payment has such a number.", code="trouble_needed")
        needs_words = self.trouble is None and self.kind is not CaseKind.NOT_RECEIVED
        if needs_words and not self.words:
            raise ValidationFailed("Say in a few words what happened.", code="words_needed")


@dataclass(frozen=True)
class Entry:
    id: UUID
    case_id: UUID
    number: int
    kind: EntryKind
    body: str = field(repr=False)
    author_user_id: UUID | None
    created_at: datetime


@dataclass
class Case:
    id: UUID
    reference: str
    parcel_id: UUID
    kind: CaseKind
    trouble: Trouble | None
    mpesa_number: str | None = field(repr=False)
    status: CaseStatus
    proved_by: ProvedBy
    visit_id: UUID
    seller_may_see: bool
    entries: int
    photos: int
    version: int
    created_at: datetime
    updated_at: datetime
    due_at: datetime | None = None
    """While it is with us: until then a person has read or answered it."""
    waits_until: datetime | None = None
    """While it is with the buyer: after that it goes on without them."""
    first_read_at: datetime | None = None
    has_objected: bool = False
    answered_by: tuple[UUID, ...] = ()
    closed_at: datetime | None = None
    closed_because: ClosedBecause | None = None

    @classmethod
    def open(
        cls,
        parcel_id: UUID,
        reference: str,
        told: Told,
        proved_by: ProvedBy,
        visit_id: UUID,
        due_at: datetime,
        now: datetime,
    ) -> "Case":
        return cls(
            id=uuid4(),
            reference=reference,
            parcel_id=parcel_id,
            kind=told.kind,
            trouble=told.trouble,
            mpesa_number=told.mpesa_number,
            status=CaseStatus.OPEN,
            proved_by=proved_by,
            visit_id=visit_id,
            seller_may_see=told.seller_may_see,
            entries=0,
            photos=0,
            version=1,
            created_at=now,
            updated_at=now,
            due_at=due_at,
        )

    @property
    def is_with_us(self) -> bool:
        return self.status in WITH_US

    @property
    def is_for_the_seller(self) -> bool:
        return is_for_the_seller(self.kind, self.trouble)

    def write(
        self, kind: EntryKind, body: str, now: datetime, *, photos: int = 0, by: UUID | None = None
    ) -> Entry:
        is_full = self.entries >= MOST_ENTRIES or self.photos + photos > MOST_PHOTOS
        if kind in (EntryKind.OPENED, EntryKind.ADDED) and is_full:
            raise Conflict("Nothing more fits into this report.", code="report_full")
        self.entries += 1
        self.photos += photos
        self._saved(now)
        return Entry(uuid4(), self.id, self.entries, kind, body, by, now)

    def read(self, now: datetime) -> bool:
        """True the first time a person sees it since it came to us."""
        if self.status is not CaseStatus.OPEN:
            return False
        self.status = CaseStatus.IN_PROGRESS
        self.first_read_at = self.first_read_at or now
        self._saved(now)
        return True

    def require_version(self, expected: int) -> None:
        if self.version != expected:
            raise StaleVersion

    def ask(self, waits_until: datetime) -> None:
        self._require_with_us()
        self.status = CaseStatus.WAITING_ON_CUSTOMER
        self.due_at, self.waits_until = None, waits_until

    def answer(self, by: UUID, waits_until: datetime) -> None:
        self._require_with_us()
        if self.has_objected and by in self.answered_by:
            raise Forbidden(
                "The buyer did not agree with your answer, so a colleague answers now.",
                code="second_person_needed",
            )
        self.status = CaseStatus.RESOLVED
        if by not in self.answered_by:
            self.answered_by = (*self.answered_by, by)
        self.due_at, self.waits_until = None, waits_until

    def heard_again(self, due_at: datetime) -> None:
        """What they write while we work on it changes no time. After a question or an answer it is
        ours again, and somebody reads it anew."""
        if self.status is CaseStatus.CLOSED:
            raise Conflict("This report is closed.", code="report_closed")
        if not self.is_with_us:
            self.status = CaseStatus.OPEN
            self.due_at, self.waits_until = due_at, None

    def object(self, due_at: datetime) -> None:
        if self.status is not CaseStatus.RESOLVED:
            raise Conflict("There is no answer to disagree with.", code="nothing_answered")
        self.has_objected = True
        self.heard_again(due_at)

    def show_the_seller(self, may_see: bool, now: datetime) -> None:
        self.seller_may_see = may_see
        self._saved(now)

    def close(self, because: ClosedBecause, now: datetime) -> None:
        self.status = CaseStatus.CLOSED
        self.closed_at, self.closed_because = now, because
        self.due_at = self.waits_until = None
        self._saved(now)

    def move_on(self, due_at: datetime, now: datetime) -> bool:
        """They were silent. A question is decided with what we have, and an answer stands."""
        if self.waits_until is None or now < self.waits_until:
            return False
        if self.status is CaseStatus.RESOLVED:
            self.close(ClosedBecause.SILENT, now)
        else:
            self.heard_again(due_at)
            self._saved(now)
        return True

    def snapshot(self) -> dict[str, Any]:
        """Never what somebody wrote."""
        return {
            "reference": self.reference,
            "parcel_id": str(self.parcel_id),
            "kind": self.kind.value,
            "status": self.status.value,
            "seller_may_see": self.seller_may_see,
        }

    def _require_with_us(self) -> None:
        if not self.is_with_us:
            raise Conflict("Somebody answered already, or it is closed.", code="case_status")

    def _saved(self, now: datetime) -> None:
        self.version += 1
        self.updated_at = now


@dataclass(frozen=True)
class CaseRules:
    working_days_to_read: int
    waits_for: timedelta
    photos_kept: timedelta
