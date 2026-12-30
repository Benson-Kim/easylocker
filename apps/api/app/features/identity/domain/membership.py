from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum
from uuid import UUID

from app.features.identity.domain.roles import ADMINISTRATORS, OrganisationKind, Role, fits
from app.shared.errors import Conflict, StaleVersion, ValidationFailed


class MemberStatus(str, Enum):
    INVITED = "invited"
    ACTIVE = "active"
    REMOVED = "removed"


@dataclass(frozen=True)
class Invitee:
    """What the inviter typed. They see this, and nothing we know about the person, unless the
    person accepts. It stays when an invitation is declined or withdrawn, for the same reason."""

    name: str
    phone: str


@dataclass
class Membership:
    """One role one person holds in one organisation."""

    id: UUID
    organisation_id: UUID
    organisation_kind: OrganisationKind
    user_id: UUID
    role: Role
    status: MemberStatus
    invitee: Invitee | None
    version: int
    created_at: datetime
    updated_at: datetime

    def __post_init__(self) -> None:
        self._check_placement(self.role)

    @classmethod
    def join(
        cls,
        member_id: UUID,
        organisation_id: UUID,
        kind: OrganisationKind,
        user_id: UUID,
        role: Role,
        now: datetime,
        *,
        invitee: Invitee | None = None,
    ) -> "Membership":
        """Waits for the person's consent when there is an invitee, and is active otherwise."""
        status = MemberStatus.INVITED if invitee else MemberStatus.ACTIVE
        return cls(member_id, organisation_id, kind, user_id, role, status, invitee, 1, now, now)

    @property
    def is_administrator(self) -> bool:
        return (
            self.status is MemberStatus.ACTIVE
            and ADMINISTRATORS.get(self.organisation_kind) is self.role
        )

    def has_ended(self, valid_for: timedelta, now: datetime) -> bool:
        """Whether nobody accepted this invitation in time."""
        return self.status is MemberStatus.INVITED and self.updated_at + valid_for <= now

    def join_again(self, now: datetime, invitee: Invitee | None, *, renews: bool = False) -> None:
        """renews an invitation that nobody has answered yet."""
        waits = renews and self.status is MemberStatus.INVITED
        if self.status is not MemberStatus.REMOVED and not waits:
            raise Conflict("This person already has this role here.", code="already_a_member")
        self.status = MemberStatus.INVITED if invitee else MemberStatus.ACTIVE
        self.invitee = invitee
        self._changed(now)

    def answer(self, accepted: bool, now: datetime) -> None:
        if self.status is not MemberStatus.INVITED:
            raise Conflict("This invitation was already answered.", code="invitation_answered")
        if accepted:
            self.status = MemberStatus.ACTIVE
            self.invitee = None
        else:
            self.status = MemberStatus.REMOVED
        self._changed(now)

    def change_role(self, expected_version: int, role: Role, now: datetime) -> None:
        self._check_current(expected_version)
        self._check_placement(role)
        self.role = role
        self._changed(now)

    def remove(self, expected_version: int, now: datetime) -> None:
        self._check_current(expected_version)
        self.status = MemberStatus.REMOVED
        self._changed(now)

    def _check_current(self, expected_version: int) -> None:
        if self.version != expected_version:
            raise StaleVersion
        if self.status is MemberStatus.REMOVED:
            raise Conflict("This person no longer has this role.", code="member_removed")

    def _check_placement(self, role: Role) -> None:
        if not fits(role, self.organisation_kind):
            raise ValidationFailed(
                "This role does not exist in this kind of organisation.", code="role_not_available"
            )

    def _changed(self, now: datetime) -> None:
        self.version += 1
        self.updated_at = now

    def snapshot(self) -> dict[str, str]:
        return {
            "organisation_id": str(self.organisation_id),
            "user_id": str(self.user_id),
            "role": self.role.value,
            "status": self.status.value,
        }
