from uuid import UUID

from sqlalchemy.orm import Session

from app.shared.errors import Unauthenticated
from app.shared.uow import UnitOfWork
from devdb.sample.adapters import SqlNotes, SqlReadings, SqlSuggestions, is_revoked
from devdb.sample.commands import NoteCommands, SubmissionCommands
from devdb.sample.policy import NotePolicy
from devdb.sample.queries import NoteQueries


def note_commands(uow: UnitOfWork) -> NoteCommands:
    return NoteCommands(uow.context, SqlNotes(uow.session), uow.audit, uow.outbox, NotePolicy())


def submission_commands(uow: UnitOfWork) -> SubmissionCommands:
    readings, suggestions = SqlReadings(uow.session), SqlSuggestions(uow.session)
    return SubmissionCommands(uow.context, readings, suggestions, uow.audit)


def check_device(session: Session, device_id: UUID) -> None:
    if is_revoked(session, device_id):
        raise Unauthenticated


def note_queries(session: Session) -> NoteQueries:
    return NoteQueries(session, SqlNotes(session), NotePolicy())
