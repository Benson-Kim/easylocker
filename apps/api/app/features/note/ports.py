from typing import Protocol
from uuid import UUID

from app.features.note.domain import Note


class Notes(Protocol):
    def add(self, note: Note) -> None: ...

    def find(self, organisation_id: UUID, note_id: UUID) -> Note | None: ...

    def save(self, note: Note, expected_version: int) -> None: ...
