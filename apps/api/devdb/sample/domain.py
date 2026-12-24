from dataclasses import dataclass
from datetime import datetime
from hashlib import scrypt
from hmac import compare_digest
from typing import Any
from uuid import UUID

from app.shared.errors import Conflict, Forbidden, StaleVersion
from app.shared.secret import Secret

ACTIVE = "active"
ARCHIVED = "archived"
STATUSES = (ACTIVE, ARCHIVED)
MAX_WRONG_GUESSES = 3


def seal_hash(note_id: UUID, passphrase: Secret) -> bytes:
    return scrypt(passphrase.reveal().encode(), salt=note_id.bytes, n=2**12, r=8, p=1)


@dataclass
class Note:
    id: UUID
    organisation_id: UUID
    title: str
    body: str
    status: str
    version: int
    created_at: datetime
    updated_at: datetime
    seal: bytes | None = None
    wrong_guesses: int = 0

    @classmethod
    def write(
        cls,
        note_id: UUID,
        organisation_id: UUID,
        title: str,
        body: str,
        now: datetime,
        passphrase: Secret | None = None,
    ) -> "Note":
        seal = seal_hash(note_id, passphrase) if passphrase else None
        return cls(note_id, organisation_id, title, body, ACTIVE, 1, now, now, seal)

    def revise(
        self, expected_version: int, now: datetime, title: str | None, body: str | None
    ) -> None:
        self._begin_change(expected_version, now)
        self.title = self.title if title is None else title
        self.body = self.body if body is None else body

    def archive(self, expected_version: int, now: datetime) -> None:
        self._begin_change(expected_version, now)
        self.status = ARCHIVED

    def unseal(self, guess: Secret, now: datetime) -> bool:
        """A wrong guess is counted. The caller must save the note either way."""
        if self.wrong_guesses >= MAX_WRONG_GUESSES:
            raise Forbidden("Too many wrong guesses.", code="seal_locked")
        if self.seal is None:
            raise Conflict("This note is not sealed.", code="not_sealed")
        self.version += 1
        self.updated_at = now
        if not compare_digest(self.seal, seal_hash(self.id, guess)):
            self.wrong_guesses += 1
            return False
        self.seal = None
        self.wrong_guesses = 0
        return True

    def _begin_change(self, expected_version: int, now: datetime) -> None:
        if self.version != expected_version:
            raise StaleVersion
        if self.status == ARCHIVED:
            raise Conflict("This note is archived and can no longer change.", code="note_archived")
        self.version += 1
        self.updated_at = now

    def snapshot(self) -> dict[str, Any]:
        return {"status": self.status, "version": self.version, "wrong_guesses": self.wrong_guesses}
