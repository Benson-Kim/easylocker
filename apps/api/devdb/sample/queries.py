from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.shared.errors import NotFound
from app.shared.pagination import Page, PageRequest, fetch_page
from app.shared.request_context import Actor
from app.shared.tenancy import within
from devdb.sample.domain import Note
from devdb.sample.policy import NotePolicy
from devdb.sample.ports import Notes
from devdb.sample.tables import NoteRow


class NoteQueries:
    def __init__(self, session: Session, notes: Notes, policy: NotePolicy) -> None:
        self._session = session
        self._notes = notes
        self._policy = policy

    def one(self, actor: Actor, note_id: UUID) -> Note:
        note = self._notes.find(self._policy.scope(actor), note_id)
        if note is None:
            raise NotFound("Note not found.")
        return note

    def page(self, actor: Actor, request: PageRequest) -> Page[NoteRow]:
        return fetch_page(
            self._session,
            within(select(NoteRow), NoteRow, self._policy.scope(actor)),
            request,
            created_at=NoteRow.created_at,
            row_id=NoteRow.id,
        )
