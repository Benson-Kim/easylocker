from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any
from uuid import UUID, uuid4

from app.features.messages.domain.failure import Failure, Unsent
from app.features.messages.domain.kinds import CODES, FOR_THE_RECIPIENT, Kind, Language

GIVEN_WHOLE = "given_whole"
"""The field with the parcels whose whole number the text held. The number itself is not in it."""

WARNED = "warned"
"""The field with the parcels whose text said that we never send payment links."""


class MessageStatus(str, Enum):
    WAITING = "waiting"
    ACCEPTED = "accepted"
    DELIVERED = "delivered"
    NOT_DELIVERED = "not_delivered"
    UNKNOWN = "unknown"
    WITHDRAWN = "withdrawn"


class AttemptStatus(str, Enum):
    """REFUSED never left the provider. FAILED did, and somebody says that it did not arrive.
    UNKNOWN may have arrived."""

    SENDING = "sending"
    ACCEPTED = "accepted"
    REFUSED = "refused"
    DELIVERED = "delivered"
    FAILED = "failed"
    UNKNOWN = "unknown"


class SentTo(str, Enum):
    RECIPIENT = "recipient"
    EARLIER_RECIPIENT = "earlier_recipient"
    SELLER = "seller"
    PERSON = "person"


EARLIER = "earlier"
"""The field of a message that also goes to the number which its recipient had before a change."""


class MessageStateError(Exception):
    """A programming error: this step does not fit the state the message is in."""


@dataclass(frozen=True)
class Accepted:
    reference: str | None
    parts: int | None = None


@dataclass(frozen=True)
class Refused:
    because: Failure


@dataclass(frozen=True)
class NoAnswer:
    """The provider may have sent it."""

    because: Failure = Failure.NO_ANSWER


Answer = Accepted | Refused | NoAnswer


@dataclass(frozen=True)
class Report:
    """What a provider says became of a message. `because` is empty when it arrived."""

    reference: str
    because: Failure | None = None

    @property
    def arrived(self) -> bool:
        return self.because is None


@dataclass
class Attempt:
    id: UUID
    number: int
    provider: str
    started_at: datetime
    status: AttemptStatus = AttemptStatus.SENDING
    reference: str | None = None
    parts: int | None = None
    because: Failure | None = None
    answered_at: datetime | None = None
    reported_at: datetime | None = None

    @property
    def may_have_arrived(self) -> bool:
        return self.status in {
            AttemptStatus.SENDING,
            AttemptStatus.ACCEPTED,
            AttemptStatus.UNKNOWN,
            AttemptStatus.DELIVERED,
        }

    @property
    def left_the_provider(self) -> bool:
        return self.status is not AttemptStatus.REFUSED

    @property
    def is_final_for_its_route(self) -> bool:
        """The same provider would do no better with it. A fault of its own does not count."""
        theirs = self.because is not None and self.because.is_the_providers
        return self.left_the_provider or not theirs

    def answer(self, answer: Answer, now: datetime) -> None:
        """A report can overtake the answer, and then it stands."""
        self.answered_at = now
        if isinstance(answer, Accepted):
            self.reference = answer.reference or self.reference
            self.parts = answer.parts or self.parts
        if self.status is not AttemptStatus.SENDING:
            return
        if isinstance(answer, Accepted):
            self.status = AttemptStatus.ACCEPTED
        else:
            refused = isinstance(answer, Refused)
            self.status = AttemptStatus.REFUSED if refused else AttemptStatus.UNKNOWN
            self.because = answer.because

    def report(self, report: Report, now: datetime) -> bool:
        """False when it says nothing new. That it arrived is never taken back."""
        if self.status in {AttemptStatus.DELIVERED, AttemptStatus.REFUSED}:
            return False
        if report.arrived:
            self.status, self.because = AttemptStatus.DELIVERED, None
        elif self.status is AttemptStatus.FAILED:
            return False
        else:
            self.status, self.because = AttemptStatus.FAILED, report.because
        self.reported_at = now
        return True

    def miss_its_report(self) -> None:
        self.status, self.because = AttemptStatus.UNKNOWN, Failure.NO_REPORT


@dataclass(frozen=True)
class About:
    """What a message is about, and whom it is for. Never their number or a code."""

    parcel_id: UUID | None = None
    also: Sequence[UUID] = ()
    seller_id: UUID | None = None
    person_id: UUID | None = None
    grant_id: UUID | None = None


@dataclass
class OutgoingMessage:
    id: UUID
    key: str
    kind: Kind
    about: About
    language: Language
    created_at: datetime
    updated_at: datetime
    not_before: datetime
    status: MessageStatus = MessageStatus.WAITING
    fields: Mapping[str, Any] = field(default_factory=dict)
    text: str | None = field(default=None, repr=False)
    template_version: int | None = None
    unsent: Unsent | None = None
    stuck_since: datetime | None = None
    delivered_at: datetime | None = None
    version: int = 1
    attempts: list[Attempt] = field(default_factory=list)

    @classmethod
    def of(
        cls,
        key: str,
        kind: Kind,
        about: About,
        language: Language,
        now: datetime,
        not_before: datetime,
        fields: Mapping[str, Any],
    ) -> "OutgoingMessage":
        return cls(uuid4(), key, kind, about, language, now, now, not_before, fields=dict(fields))

    @property
    def holds_a_code(self) -> bool:
        return self.kind in CODES

    @property
    def is_for_the_recipient(self) -> bool:
        return self.kind in FOR_THE_RECIPIENT

    @property
    def is_waiting(self) -> bool:
        return self.status is MessageStatus.WAITING

    @property
    def has_failed(self) -> bool:
        return self.status in {MessageStatus.NOT_DELIVERED, MessageStatus.UNKNOWN}

    @property
    def last(self) -> Attempt | None:
        return self.attempts[-1] if self.attempts else None

    @property
    def being_sent(self) -> Attempt | None:
        return self.last if self.last and self.last.status is AttemptStatus.SENDING else None

    @property
    def sends(self) -> int:
        """How often a phone may have rung for it."""
        return sum(attempt.left_the_provider for attempt in self.attempts)

    def attempt(self, attempt_id: UUID) -> Attempt:
        return next(attempt for attempt in self.attempts if attempt.id == attempt_id)

    def write(self, template_version: int, text: str | None) -> None:
        """The text is kept so that people can look up what was said, unless it holds a code."""
        if self.holds_a_code and text is not None:
            raise MessageStateError("a text with a code is never kept")
        self.template_version, self.text = template_version, text

    def begin(self, provider: str, now: datetime, *, named_by_us: bool) -> Attempt:
        """`named_by_us` is for a provider that uses our name for the attempt in its reports."""
        if not self.is_waiting or self.being_sent:
            raise MessageStateError("only a waiting message is sent")
        attempt = Attempt(uuid4(), len(self.attempts) + 1, provider, now)
        attempt.reference = str(attempt.id) if named_by_us else None
        self.attempts.append(attempt)
        self._saved(now)
        return attempt

    def answered(self, attempt_id: UUID, answer: Answer, now: datetime) -> None:
        attempt = self.attempt(attempt_id)
        attempt.answer(answer, now)
        if self.is_waiting and attempt.status is AttemptStatus.ACCEPTED:
            self.status = MessageStatus.ACCEPTED
            self.stuck_since = None
        self._saved(now)

    def reported(self, attempt_id: UUID, report: Report, now: datetime) -> bool:
        """Whether it changed what we know. One attempt that arrived is enough, also after we had
        given up. A failure counts only while the message still depends on that attempt."""
        attempt = self.attempt(attempt_id)
        if not attempt.report(report, now):
            return False
        if report.arrived:
            if self.status is not MessageStatus.DELIVERED:
                self.status, self.delivered_at = MessageStatus.DELIVERED, now
                self.unsent = self.stuck_since = None
        elif attempt is self.last and self.status in {
            MessageStatus.ACCEPTED,
            MessageStatus.UNKNOWN,
        }:
            self.status = MessageStatus.WAITING
        self._saved(now)
        return True

    def report_missing(self, attempt_id: UUID, now: datetime) -> bool:
        attempt = self.attempt(attempt_id)
        if attempt.status is not AttemptStatus.ACCEPTED:
            return False
        attempt.miss_its_report()
        if self.status is MessageStatus.ACCEPTED:
            self.status = MessageStatus.WAITING
        self._saved(now)
        return True

    def lost_its_answer(self, now: datetime) -> None:
        """The server stopped between sending and writing the answer down."""
        attempt = self.being_sent
        if attempt is not None:
            attempt.answer(NoAnswer(), now)
            self._saved(now)

    def found_no_way(self, now: datetime) -> None:
        """No provider took it. It waits, and since when tells how long nothing gets out."""
        self.stuck_since = self.stuck_since or now
        self._saved(now)

    def wait_until(self, moment: datetime, now: datetime) -> None:
        self.not_before = moment
        self._saved(now)

    def withdraw(self, because: Unsent, now: datetime) -> None:
        """Nothing more is sent. What was sent before may still arrive."""
        self._require_waiting()
        sent = any(attempt.may_have_arrived for attempt in self.attempts)
        self.status = MessageStatus.UNKNOWN if sent else MessageStatus.WITHDRAWN
        self.unsent, self.stuck_since = because, None
        self._saved(now)

    def give_up(self, now: datetime, because: Unsent | None = None) -> None:
        """A person has to take over. UNKNOWN when one of the attempts may have arrived."""
        self._require_waiting()
        sent = any(attempt.may_have_arrived for attempt in self.attempts)
        self.status = MessageStatus.UNKNOWN if sent else MessageStatus.NOT_DELIVERED
        self.unsent, self.stuck_since = because, None
        self._saved(now)

    def _require_waiting(self) -> None:
        if not self.is_waiting:
            raise MessageStateError("the message waits for nothing")

    def _saved(self, now: datetime) -> None:
        self.version += 1
        self.updated_at = now
