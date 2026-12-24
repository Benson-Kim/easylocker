from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from uuid import UUID

from app.shared.errors import ValidationFailed
from app.shared.secret import Secret

MIN_PASSWORD_LENGTH = 12
MAX_PASSWORD_LENGTH = 128
MIN_DISTINCT_CHARACTERS = 5


class UserStatus(str, Enum):
    ACTIVE = "active"
    LOCKED = "locked"
    DISABLED = "disabled"


@dataclass
class User:
    id: UUID
    phone: str | None
    email: str | None
    password_hash: str | None
    full_name: str
    status: UserStatus
    last_login_at: datetime | None
    version: int
    created_at: datetime
    updated_at: datetime

    @classmethod
    def known_by_phone(cls, user_id: UUID, phone: str, full_name: str, now: datetime) -> "User":
        return cls._new(user_id, phone, None, full_name, now)

    @classmethod
    def known_by_email(cls, user_id: UUID, email: str, full_name: str, now: datetime) -> "User":
        return cls._new(user_id, None, email, full_name, now)

    @classmethod
    def decoy(cls, user_id: UUID, now: datetime) -> "User":
        """Stands in for an account that does not exist, so that a sign-in takes the same steps
        either way. It is never stored, and nothing matches its secrets."""
        return cls._new(user_id, None, None, "", now)

    @classmethod
    def _new(
        cls, user_id: UUID, phone: str | None, email: str | None, full_name: str, now: datetime
    ) -> "User":
        return cls(
            id=user_id,
            phone=phone,
            email=email,
            password_hash=None,
            full_name=full_name,
            status=UserStatus.ACTIVE,
            last_login_at=None,
            version=1,
            created_at=now,
            updated_at=now,
        )

    @property
    def may_sign_in(self) -> bool:
        """Wrong guesses never close an account: they slow down whoever makes them."""
        return self.status is not UserStatus.DISABLED

    def record_sign_in(self, now: datetime) -> None:
        self.status = UserStatus.ACTIVE
        self.last_login_at = now
        self.updated_at = now

    def replace_password_sign_in(self, email: str, password_hash: str, now: datetime) -> None:
        self.email = email
        self.password_hash = password_hash
        self.version += 1
        self.updated_at = now

    def strengthen_hash(self, password_hash: str) -> None:
        """The same password under newer hash settings."""
        self.password_hash = password_hash


def check_new_password(password: Secret, email: str) -> None:
    text = password.reveal()
    if not MIN_PASSWORD_LENGTH <= len(text) <= MAX_PASSWORD_LENGTH:
        problem = f"Use {MIN_PASSWORD_LENGTH} to {MAX_PASSWORD_LENGTH} characters."
    elif len(set(text)) < MIN_DISTINCT_CHARACTERS:
        problem = "Use more different characters."
    elif email.partition("@")[0] in text.lower() and len(email.partition("@")[0]) > 2:
        problem = "Leave your email name out of the password."
    else:
        return
    raise ValidationFailed(problem, code="weak_password")
