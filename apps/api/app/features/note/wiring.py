from typing import Annotated

from fastapi import Depends

from app.features.note.adapters import SqlNotes
from app.features.note.commands import NoteCommands
from app.features.note.policy import NotePolicy
from app.features.note.queries import NoteQueries
from app.shared.http.dependencies import ReadSession
from app.shared.uow import UnitOfWork


def note_commands(uow: UnitOfWork) -> NoteCommands:
    return NoteCommands(uow.context, SqlNotes(uow.session), uow.audit, uow.outbox, NotePolicy())


def note_queries(session: ReadSession) -> NoteQueries:
    return NoteQueries(session, SqlNotes(session), NotePolicy())


Queries = Annotated[NoteQueries, Depends(note_queries)]
