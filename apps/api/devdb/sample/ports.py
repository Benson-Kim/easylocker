from dataclasses import dataclass
from datetime import datetime
from typing import Protocol
from uuid import UUID

from app.shared.scope import Scope
from devdb.sample.domain import Note


@dataclass(frozen=True)
class Reading:
    device_id: UUID
    sequence: int
    text: str
    received_at: datetime


class Notes(Protocol):
    def add(self, note: Note) -> None: ...

    def find(self, scope: Scope, note_id: UUID) -> Note | None: ...

    def find_locked(self, scope: Scope, note_id: UUID) -> Note | None: ...

    def save(self, scope: Scope, note: Note, expected_version: int) -> None: ...


class Readings(Protocol):
    def add(self, reading: Reading) -> bool:
        """False when this device already sent this sequence number."""

    def quarantine(self, reading: Reading, reason: str) -> None: ...


class Suggestions(Protocol):
    def add(self, suggestion_id: UUID, text: str, now: datetime) -> None: ...
