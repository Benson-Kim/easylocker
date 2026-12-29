from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from hashlib import sha256
from typing import Any
from uuid import UUID, uuid4

from app.shared.errors import Conflict, Forbidden, StaleVersion, ValidationFailed


class Language(str, Enum):
    ENGLISH = "en"
    SWAHILI = "sw"


class TermsStatus(str, Enum):
    DRAFT = "draft"
    PUBLISHED = "published"
    WITHDRAWN = "withdrawn"


class TermsStep(str, Enum):
    WRITTEN = "written"
    PUBLISHED = "published"
    WITHDRAWN = "withdrawn"


@dataclass(frozen=True)
class TermsText:
    """Exactly what a seller is shown. Nobody changes a word of it: another text is another
    version."""

    english: str = field(repr=False)
    swahili: str = field(repr=False)
    what_changed: str = field(repr=False)

    def in_language(self, language: Language) -> str:
        return self.english if language is Language.ENGLISH else self.swahili

    def digest(self, language: Language) -> str:
        return digest_of(self.in_language(language))


def digest_of(text: str) -> str:
    return sha256(text.encode()).hexdigest()


@dataclass
class Terms:
    """What sellers agree to. One person writes it down, another one publishes exactly that, and
    it starts after the notice that sellers were promised."""

    id: UUID
    text: TermsText
    approved_reference: str = field(repr=False)
    wanted_start: datetime | None
    written_by: UUID
    status: TermsStatus
    version: int
    created_at: datetime
    updated_at: datetime
    number: int | None = None
    starts_at: datetime | None = None
    published_by: UUID | None = None
    published_at: datetime | None = None
    withdrawn_by: UUID | None = None
    withdrawn_at: datetime | None = None

    @classmethod
    def write(
        cls,
        text: TermsText,
        approved_reference: str,
        wanted_start: datetime | None,
        by: UUID,
        now: datetime,
    ) -> "Terms":
        return cls(
            uuid4(),
            text,
            approved_reference,
            wanted_start,
            by,
            TermsStatus.DRAFT,
            1,
            now,
            now,
        )

    def require_version(self, expected: int) -> None:
        if self.version != expected:
            raise StaleVersion

    def publish(self, by: UUID, number: int, notice: timedelta, now: datetime) -> None:
        """notice is nothing while no terms were ever in force: nobody has agreed to others."""
        self._require(TermsStatus.DRAFT)
        if by == self.written_by:
            raise Forbidden(
                "Somebody else has to read and publish what you wrote.",
                code="second_person_needed",
            )
        earliest = now + notice
        if self.wanted_start is not None and self.wanted_start < earliest:
            raise ValidationFailed(
                "Sellers have to hear of it earlier than that. Withdraw this one, and write it"
                " with a later start.",
                code="notice_too_short",
            )
        self.status, self.number = TermsStatus.PUBLISHED, number
        self.starts_at = self.wanted_start or earliest
        self.published_by, self.published_at = by, now
        self._touch(now)

    def withdraw(self, by: UUID, now: datetime) -> None:
        """Only before it starts. What sellers have agreed to stays readable for ever."""
        if self.status is TermsStatus.PUBLISHED and self.has_started(now):
            raise Conflict(
                "These terms are in force. Publish others to replace them.", code="terms_in_force"
            )
        if self.status is TermsStatus.WITHDRAWN:
            raise _wrong_status(self.status)
        self.status = TermsStatus.WITHDRAWN
        self.withdrawn_by, self.withdrawn_at = by, now
        self._touch(now)

    def has_started(self, now: datetime) -> bool:
        return self.starts_at is not None and self.starts_at <= now

    def snapshot(self) -> dict[str, Any]:
        return {
            "status": self.status.value,
            "number": self.number,
            "starts_at": self.starts_at.isoformat() if self.starts_at else None,
            "digest_en": self.text.digest(Language.ENGLISH),
            "digest_sw": self.text.digest(Language.SWAHILI),
        }

    def _require(self, status: TermsStatus) -> None:
        if self.status is not status:
            raise _wrong_status(self.status)

    def _touch(self, now: datetime) -> None:
        self.version += 1
        self.updated_at = now


def _wrong_status(status: TermsStatus) -> Conflict:
    return Conflict(
        "This is not possible for these terms any more.",
        code="terms_status",
        details={"status": status.value},
    )


@dataclass(frozen=True)
class Acceptance:
    """One seller agreed to one text, by one person who may bind it. It is never changed."""

    id: UUID
    terms_id: UUID
    organisation_id: UUID
    accepted_by: UUID
    language: Language
    digest: str
    accepted_at: datetime
