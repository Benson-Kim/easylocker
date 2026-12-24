from dataclasses import dataclass, field
from datetime import datetime, timedelta
from uuid import UUID

VALID_FOR = timedelta(minutes=10)
MAX_ATTEMPTS = 5
DIGITS = 6
WRONG_TRIES_A_DAY = 30
KEPT_FOR_TRUSTED = 10
COUNTED_FOR = timedelta(days=1)
NO_CODE = bytes(32)


def may_still_guess(wrong_today: int, *, trusted: bool) -> bool:
    """Bounds the wrong tries on one account's codes in a day. Strangers cannot use up the last
    few, which are for people who also proved something else: the password, or a place this
    account signed in from before."""
    return wrong_today < WRONG_TRIES_A_DAY + (KEPT_FOR_TRUSTED if trusted else 0)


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
