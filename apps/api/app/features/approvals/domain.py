from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any
from uuid import UUID, uuid4

from app.shared.errors import Conflict, Forbidden, StaleVersion
from app.shared.ports import Subject


class ApprovalKind(str, Enum):
    """What two people agree to. subject_id names the one record it is about."""

    EXTRA_CODE = "extra_code"
    TAKE_CUSTODY = "take_custody"
    ACCEPT_HAND_OVER = "accept_hand_over"
    CORRECT_HOLDER = "correct_holder"
    CHANGE_RECIPIENT_PHONE = "change_recipient_phone"

    def about(self, subject_id: UUID) -> Subject:
        return Subject(_ABOUT[self], subject_id)


_ABOUT = {
    ApprovalKind.EXTRA_CODE: "access_grant",
    ApprovalKind.TAKE_CUSTODY: "parcel",
    ApprovalKind.ACCEPT_HAND_OVER: "custody_exception",
    ApprovalKind.CORRECT_HOLDER: "custody_correction",
    ApprovalKind.CHANGE_RECIPIENT_PHONE: "recipient_phone_change",
}


class ApprovalStatus(str, Enum):
    OPEN = "open"
    APPROVED = "approved"
    DECLINED = "declined"
    LAPSED = "lapsed"
    USED = "used"


@dataclass
class Approval:
    """Two different people agree to one step on one record. The one who asks is the first, and
    the second approves in their own session. It is used once, and not after expires_at."""

    id: UUID
    kind: ApprovalKind
    subject_id: UUID
    reason: str = field(repr=False)
    requested_by: UUID
    status: ApprovalStatus
    expires_at: datetime
    decided_by: UUID | None
    decided_at: datetime | None
    used_at: datetime | None
    version: int
    created_at: datetime
    updated_at: datetime

    @classmethod
    def ask(
        cls,
        kind: ApprovalKind,
        subject_id: UUID,
        reason: str,
        by: UUID,
        valid_for: timedelta,
        now: datetime,
    ) -> "Approval":
        return cls(
            id=uuid4(),
            kind=kind,
            subject_id=subject_id,
            reason=reason,
            requested_by=by,
            status=ApprovalStatus.OPEN,
            expires_at=now + valid_for,
            decided_by=None,
            decided_at=None,
            used_at=None,
            version=1,
            created_at=now,
            updated_at=now,
        )

    @property
    def people(self) -> tuple[UUID, UUID] | None:
        """Both of them, once the second has approved."""
        if self.decided_by is None or self.status is ApprovalStatus.DECLINED:
            return None
        return self.requested_by, self.decided_by

    def has_expired(self, now: datetime) -> bool:
        return self.expires_at <= now

    def require_version(self, expected: int) -> None:
        if self.version != expected:
            raise StaleVersion

    def approve(self, by: UUID, now: datetime) -> None:
        self._require_open(now)
        if by == self.requested_by:
            raise Forbidden(
                "Someone else has to approve what you asked for.", code="second_person_needed"
            )
        self._decide(ApprovalStatus.APPROVED, by, now)

    def decline(self, by: UUID, now: datetime) -> None:
        self._require_open(now)
        self._decide(ApprovalStatus.DECLINED, by, now)

    def lapse(self, now: datetime) -> None:
        """Nobody decided in time."""
        if self.status is not ApprovalStatus.OPEN or not self.has_expired(now):
            raise Conflict("This request is not over yet.", code="request_open")
        self.status = ApprovalStatus.LAPSED
        self._touch(now)

    def use(self, kind: ApprovalKind, subject_id: UUID, now: datetime) -> tuple[UUID, UUID]:
        """Spends it on the step it was given for, and says who approved."""
        people = self.people
        fits = (self.kind, self.subject_id) == (kind, subject_id)
        if not fits or self.status is not ApprovalStatus.APPROVED or people is None:
            raise Conflict("Two people have not approved this.", code="approval_needed")
        if self.has_expired(now):
            raise Conflict("The approval is too old. Ask again.", code="approval_expired")
        self.status = ApprovalStatus.USED
        self.used_at = now
        self._touch(now)
        return people

    def snapshot(self) -> dict[str, Any]:
        return {
            "kind": self.kind.value,
            "subject_id": str(self.subject_id),
            "status": self.status.value,
            "requested_by": str(self.requested_by),
            "decided_by": str(self.decided_by) if self.decided_by else None,
        }

    def _require_open(self, now: datetime) -> None:
        if self.status is not ApprovalStatus.OPEN:
            raise Conflict(f"This request was already {self.status.value}.", code="request_closed")
        if self.has_expired(now):
            raise Conflict("This request is too old. Ask again.", code="approval_expired")

    def _decide(self, status: ApprovalStatus, by: UUID, now: datetime) -> None:
        self.status = status
        self.decided_by = by
        self.decided_at = now
        self._touch(now)

    def _touch(self, now: datetime) -> None:
        self.version += 1
        self.updated_at = now
