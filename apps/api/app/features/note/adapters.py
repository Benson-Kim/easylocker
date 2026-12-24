from dataclasses import asdict
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.features.note.domain import Note
from app.features.note.tables import NoteRow
from app.shared.versioning import update_versioned


def to_note(row: NoteRow) -> Note:
    return Note(
        id=row.id,
        organisation_id=row.organisation_id,
        title=row.title,
        body=row.body,
        status=row.status,
        version=row.version,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


class SqlNotes:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, note: Note) -> None:
        self._session.add(NoteRow(**asdict(note)))

    def find(self, organisation_id: UUID, note_id: UUID) -> Note | None:
        row = self._session.scalars(
            select(NoteRow).where(NoteRow.id == note_id, NoteRow.organisation_id == organisation_id)
        ).one_or_none()
        return to_note(row) if row else None

    def save(self, note: Note, expected_version: int) -> None:
        update_versioned(
            self._session,
            NoteRow,
            note.id,
            expected_version=expected_version,
            values={
                "title": note.title,
                "body": note.body,
                "status": note.status,
                "updated_at": note.updated_at,
            },
        )
