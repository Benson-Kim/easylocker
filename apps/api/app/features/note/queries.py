from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.features.note.domain import Note
from app.features.note.policy import NotePolicy
from app.features.note.ports import Notes
from app.features.note.tables import NoteRow
from app.shared.pagination import Page, PageRequest, fetch_page
from app.shared.request_context import Actor


class NoteQueries:
    def __init__(self, session: Session, notes: Notes, policy: NotePolicy) -> None:
        self._session = session
        self._notes = notes
        self._policy = policy

    def one(self, actor: Actor, note_id: UUID) -> Note:
        return self._policy.ensure_may_access(
            actor, self._notes.find(actor.organisation_id, note_id)
        )

    def page(self, actor: Actor, request: PageRequest) -> Page[NoteRow]:
        return fetch_page(
            self._session,
            select(NoteRow).where(NoteRow.organisation_id == actor.organisation_id),
            request,
            created_at=NoteRow.created_at,
            row_id=NoteRow.id,
        )
