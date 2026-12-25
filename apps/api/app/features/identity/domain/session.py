from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from uuid import UUID

from app.shared.errors import Conflict

REISSUE_WITHIN = timedelta(minutes=10)
FRESH_FOR = timedelta(minutes=15)


class Method(str, Enum):
    PASSWORD = "password"  # noqa: S105
    CODE = "code"
    PASSWORD_AND_CODE = "password_and_code"  # noqa: S105


@dataclass
class Session:
    id: UUID
    user_id: UUID
    token_hash: bytes = field(repr=False)
    method: Method
    organisation_id: UUID | None
    created_ip: str | None
    expires_at: datetime
    first_used_at: datetime | None
    revoked_at: datetime | None
    created_at: datetime
    updated_at: datetime

    @classmethod
    def open(
        cls,
        session_id: UUID,
        user_id: UUID,
        token_hash: bytes,
        method: Method,
        now: datetime,
        *,
        lasts: timedelta,
        organisation_id: UUID | None,
        created_ip: str | None,
    ) -> "Session":
        return cls(
            id=session_id,
            user_id=user_id,
            token_hash=token_hash,
            method=method,
            organisation_id=organisation_id,
            created_ip=created_ip,
            expires_at=now + lasts,
            first_used_at=None,
            revoked_at=None,
            created_at=now,
            updated_at=now,
        )

    def is_live(self, now: datetime) -> bool:
        return self.revoked_at is None and now < self.expires_at

    def reissue(self, token_hash: bytes, now: datetime) -> None:
        """Replaces a token whose answer never arrived. A token that was used did arrive."""
        lost = self.first_used_at is None and now < self.created_at + REISSUE_WITHIN
        if not lost or not self.is_live(now):
            raise Conflict("Sign in again to continue.", code="sign_in_again")
        self.token_hash = token_hash
        self.updated_at = now

    def proves_phone(self, now: datetime) -> bool:
        """Whether the person showed very recently that they hold the phone."""
        return self.method is Method.CODE and now < self.created_at + FRESH_FOR

    def is_fresh(self, now: datetime) -> bool:
        """Whether the person signed in only minutes ago, in any way."""
        return self.is_live(now) and now < self.created_at + FRESH_FOR

    def act_for(self, organisation_id: UUID, now: datetime) -> None:
        self.organisation_id = organisation_id
        self.updated_at = now

    def revoke(self, now: datetime) -> None:
        if self.revoked_at is None:
            self.revoked_at = now
            self.updated_at = now
