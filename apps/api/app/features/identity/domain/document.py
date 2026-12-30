from dataclasses import dataclass, field
from datetime import date, datetime
from enum import Enum
from typing import Any
from uuid import UUID

from app.shared.errors import Conflict, StaleVersion

SHA256_BYTES = 32


class DocumentKind(str, Enum):
    KYC = "kyc"
    LICENCE = "licence"
    INSURANCE = "insurance"
    PERMIT = "permit"
    CONTRACT = "contract"
    EVIDENCE = "evidence"


class ReviewStatus(str, Enum):
    PENDING = "pending"
    ACCEPTED = "accepted"
    REJECTED = "rejected"


@dataclass(frozen=True)
class StoredObject:
    """What the store says about a file, whatever the person who sent it claimed."""

    key: str = field(repr=False)
    content_sha256: bytes
    mime: str
    size_bytes: int

    def __post_init__(self) -> None:
        if len(self.content_sha256) != SHA256_BYTES or self.size_bytes < 1:
            raise ValueError("the store described a file that cannot exist")


@dataclass
class Document:
    """The content is in the object store and never changes. Only the review does."""

    id: UUID
    organisation_id: UUID
    kind: DocumentKind
    content: StoredObject
    review_status: ReviewStatus
    reviewed_by: UUID | None
    expires_on: date | None
    version: int
    created_at: datetime
    updated_at: datetime

    @classmethod
    def attach(
        cls,
        document_id: UUID,
        organisation_id: UUID,
        kind: DocumentKind,
        content: StoredObject,
        expires_on: date | None,
        now: datetime,
    ) -> "Document":
        return cls(
            id=document_id,
            organisation_id=organisation_id,
            kind=kind,
            content=content,
            review_status=ReviewStatus.PENDING,
            reviewed_by=None,
            expires_on=expires_on,
            version=1,
            created_at=now,
            updated_at=now,
        )

    def accept(self, expected_version: int, reviewer: UUID, now: datetime) -> None:
        self._review(ReviewStatus.ACCEPTED, expected_version, reviewer, now)

    def reject(self, expected_version: int, reviewer: UUID, now: datetime) -> None:
        self._review(ReviewStatus.REJECTED, expected_version, reviewer, now)

    def _review(
        self, outcome: ReviewStatus, expected_version: int, reviewer: UUID, now: datetime
    ) -> None:
        if self.version != expected_version:
            raise StaleVersion
        if self.review_status is not ReviewStatus.PENDING:
            raise Conflict("This document was already reviewed.", code="already_reviewed")
        self.review_status = outcome
        self.reviewed_by = reviewer
        self.version += 1
        self.updated_at = now

    def snapshot(self) -> dict[str, Any]:
        return {
            "organisation_id": str(self.organisation_id),
            "kind": self.kind.value,
            "review_status": self.review_status.value,
        }
