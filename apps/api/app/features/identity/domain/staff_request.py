from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any
from uuid import UUID, uuid4

from app.features.identity.domain.roles import Role
from app.shared.errors import Conflict, Forbidden, StaleVersion


class StaffRequestStatus(str, Enum):
    """ALONE and EMERGENCY are records of a role that nobody else agreed to: the first colleague of
    the first administrator, and the way in from the server itself."""

    OPEN = "open"
    APPROVED = "approved"
    DECLINED = "declined"
    LAPSED = "lapsed"
    ALONE = "alone"
    EMERGENCY = "emergency"


@dataclass(frozen=True)
class NewColleague:
    """Somebody who has no role with the platform yet, or none that is to be changed."""

    full_name: str
    phone: str = field(repr=False)


@dataclass(frozen=True)
class PresentRole:
    """The role that the new one takes the place of, as the first of the two saw it."""

    member_id: UUID
    version: int


def already_asked() -> Conflict:
    return Conflict(
        "Someone already asked for a role for this person. Approve or decline that request.",
        code="staff_already_requested",
    )


@dataclass
class StaffRequest:
    """One person asks for a staff role for somebody, and it is given when a second one agrees."""

    id: UUID
    organisation_id: UUID
    about: NewColleague | PresentRole
    role: Role
    reason: str = field(repr=False)
    requested_by: UUID | None
    status: StaffRequestStatus
    expires_at: datetime
    decided_by: UUID | None
    decided_at: datetime | None
    member_id: UUID | None
    version: int
    created_at: datetime
    updated_at: datetime

    @classmethod
    def ask(
        cls,
        organisation_id: UUID,
        about: NewColleague | PresentRole,
        role: Role,
        reason: str,
        by: UUID,
        valid_for: timedelta,
        now: datetime,
    ) -> "StaffRequest":
        member_id = about.member_id if isinstance(about, PresentRole) else None
        return cls(
            id=uuid4(),
            organisation_id=organisation_id,
            about=about,
            role=role,
            reason=reason,
            requested_by=by,
            status=StaffRequestStatus.OPEN,
            expires_at=now + valid_for,
            decided_by=None,
            decided_at=None,
            member_id=member_id,
            version=1,
            created_at=now,
            updated_at=now,
        )

    @classmethod
    def without_a_second(
        cls,
        organisation_id: UUID,
        member_id: UUID,
        role: Role,
        reason: str,
        by: UUID | None,
        status: StaffRequestStatus,
        now: datetime,
    ) -> "StaffRequest":
        """Only for the record."""
        return cls(
            id=uuid4(),
            organisation_id=organisation_id,
            about=PresentRole(member_id, 1),
            role=role,
            reason=reason,
            requested_by=by,
            status=status,
            expires_at=now,
            decided_by=None,
            decided_at=None,
            member_id=member_id,
            version=1,
            created_at=now,
            updated_at=now,
        )

    def require_version(self, expected: int) -> None:
        if self.version != expected:
            raise StaleVersion

    def has_expired(self, now: datetime) -> bool:
        return self.expires_at <= now

    def approve(self, by: UUID, now: datetime) -> None:
        self._require_open()
        if self.has_expired(now):
            raise Conflict("This request is too old. Ask again.", code="approval_expired")
        if by == self.requested_by:
            raise Forbidden(
                "Someone else has to approve what you asked for.", code="second_person_needed"
            )
        self._decide(StaffRequestStatus.APPROVED, by, now)

    def gave(self, member_id: UUID) -> None:
        """The membership that came of it. An invited person still has to accept."""
        self.member_id = member_id

    def decline(self, by: UUID, now: datetime) -> None:
        """Whoever asked may take it back this way."""
        self._require_open()
        self._decide(StaffRequestStatus.DECLINED, by, now)

    def lapse(self, now: datetime) -> None:
        self._require_open()
        self.status = StaffRequestStatus.LAPSED
        self._touch(now)

    def snapshot(self) -> dict[str, Any]:
        return {
            "role": self.role.value,
            "member_id": str(self.member_id) if self.member_id else None,
            "status": self.status.value,
            "requested_by": str(self.requested_by) if self.requested_by else None,
        }

    def _require_open(self) -> None:
        if self.status is not StaffRequestStatus.OPEN:
            raise Conflict(f"This request was already {self.status.value}.", code="request_closed")

    def _decide(self, status: StaffRequestStatus, by: UUID, now: datetime) -> None:
        self.status = status
        self.decided_by = by
        self.decided_at = now
        self._touch(now)

    def _touch(self, now: datetime) -> None:
        self.version += 1
        self.updated_at = now
