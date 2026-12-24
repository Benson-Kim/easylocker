from dataclasses import dataclass
from datetime import datetime
from typing import Any
from uuid import UUID

from app.shared.errors import Conflict, StaleVersion

ACTIVE = "active"
ARCHIVED = "archived"
STATUSES = (ACTIVE, ARCHIVED)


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

    @classmethod
    def write(
        cls, note_id: UUID, organisation_id: UUID, title: str, body: str, now: datetime
    ) -> "Note":
        return cls(note_id, organisation_id, title, body, ACTIVE, 1, now, now)

    def revise(
        self, expected_version: int, now: datetime, title: str | None, body: str | None
    ) -> None:
        self._begin_change(expected_version, now)
        self.title = self.title if title is None else title
        self.body = self.body if body is None else body

    def archive(self, expected_version: int, now: datetime) -> None:
        self._begin_change(expected_version, now)
        self.status = ARCHIVED

    def _begin_change(self, expected_version: int, now: datetime) -> None:
        if self.version != expected_version:
            raise StaleVersion
        if self.status == ARCHIVED:
            raise Conflict("This note is archived and can no longer change.", code="note_archived")
        self.version += 1
        self.updated_at = now

    def snapshot(self) -> dict[str, Any]:
        return {
            "title": self.title,
            "body": self.body,
            "status": self.status,
            "version": self.version,
        }
