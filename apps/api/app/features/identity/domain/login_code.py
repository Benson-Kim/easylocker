from dataclasses import dataclass, field
from datetime import datetime, timedelta
from uuid import UUID

VALID_FOR = timedelta(minutes=10)
MAX_ATTEMPTS = 5
DIGITS = 6
NO_CODE = bytes(32)


@dataclass
class LoginCode:
    id: UUID
    user_id: UUID
    code_hmac: bytes = field(repr=False)
    expires_at: datetime
    attempts: int
    consumed_at: datetime | None
    created_at: datetime
    updated_at: datetime

    @classmethod
    def issue(cls, code_id: UUID, user_id: UUID, code_hmac: bytes, now: datetime) -> "LoginCode":
        return cls(code_id, user_id, code_hmac, now + VALID_FOR, 0, None, now, now)

    @classmethod
    def decoy(cls, code_id: UUID, user_id: UUID, now: datetime) -> "LoginCode":
        """Stands in when no code is waiting. It has already expired."""
        return cls(code_id, user_id, NO_CODE, now, 0, None, now, now)

    def try_with(self, matches: bool, now: datetime) -> bool:
        """Spends the code when it matches, and an attempt when it does not."""
        if self.consumed_at is not None or now >= self.expires_at or self.attempts >= MAX_ATTEMPTS:
            return False
        self.updated_at = now
        if not matches:
            self.attempts += 1
            return False
        self.consumed_at = now
        return True

    def retire(self, now: datetime) -> None:
        """Makes room for a newer code."""
        self.consumed_at = now
        self.updated_at = now
