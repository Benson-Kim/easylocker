from dataclasses import asdict
from datetime import datetime
from uuid import UUID

from sqlalchemy import or_, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.shared.scope import Scope
from app.shared.tenancy import Reach, within
from app.shared.versioning import update_versioned
from devdb.sample.domain import Note
from devdb.sample.ports import Reading
from devdb.sample.tables import (
    NoteLoanRow,
    NoteReadingRow,
    NoteRow,
    NoteSuggestionRow,
    QuarantinedReadingRow,
    RevokedDeviceRow,
)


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
        seal=row.seal,
        wrong_guesses=row.wrong_guesses,
    )


class SqlNotes:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, note: Note) -> None:
        self._session.add(NoteRow(**asdict(note)))

    def find(self, scope: Scope, note_id: UUID) -> Note | None:
        return self._load(scope, note_id, locked=False)

    def find_locked(self, scope: Scope, note_id: UUID) -> Note | None:
        """Holds the row until the transaction ends. Everyone who writes this note's events must
        hold it, or ordered consumers could see them out of order."""
        return self._load(scope, note_id, locked=True)

    def _load(self, scope: Scope, note_id: UUID, *, locked: bool) -> Note | None:
        statement = within(select(NoteRow).where(NoteRow.id == note_id), NoteRow, scope)
        if locked:
            statement = statement.with_for_update().execution_options(populate_existing=True)
        row = self._session.scalars(statement).one_or_none()
        return to_note(row) if row else None

    def save(self, scope: Scope, note: Note, expected_version: int) -> None:
        update_versioned(
            self._session,
            NoteRow,
            note.id,
            reach=scope,
            expected_version=expected_version,
            new_version=note.version,
            values={
                "title": note.title,
                "body": note.body,
                "status": note.status,
                "seal": note.seal,
                "wrong_guesses": note.wrong_guesses,
                "updated_at": note.updated_at,
            },
        )


class SqlReadings:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, reading: Reading) -> bool:
        added = self._session.execute(
            insert(NoteReadingRow)
            .values(
                device_id=reading.device_id,
                sequence=reading.sequence,
                text=reading.text,
                created_at=reading.received_at,
            )
            .on_conflict_do_nothing(index_elements=["device_id", "sequence"])
            .returning(NoteReadingRow.id)
        )
        return added.first() is not None

    def quarantine(self, reading: Reading, reason: str) -> None:
        self._session.execute(
            insert(QuarantinedReadingRow)
            .values(
                device_id=reading.device_id,
                sequence=reading.sequence,
                received=reading.text.encode(),
                reason=reason,
                created_at=reading.received_at,
            )
            .on_conflict_do_nothing(index_elements=["device_id", "sequence"])
        )


def is_revoked(session: Session, device_id: UUID) -> bool:
    return session.get(RevokedDeviceRow, device_id) is not None


def reach_of_loans(scope: Scope) -> Reach:
    """Lender and borrower both see a loan. Everyone else is told it does not exist."""
    if scope.everything:
        return scope
    return or_(
        NoteLoanRow.lender_organisation_id == scope.organisation_id,
        NoteLoanRow.borrower_organisation_id == scope.organisation_id,
    )


class SqlSuggestions:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, suggestion_id: UUID, text: str, now: datetime) -> None:
        self._session.add(NoteSuggestionRow(id=suggestion_id, text=text, created_at=now))
