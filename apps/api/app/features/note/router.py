from datetime import datetime
from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.features.note.commands import ArchiveNote, ReviseNote, WriteNote
from app.features.note.wiring import Queries, note_commands
from app.shared.http.dependencies import CurrentContext, Paging, RequestModel, Writes

router = APIRouter(prefix="/notes", tags=["notes"])

Title = Annotated[str, Field(min_length=1, max_length=200)]
Body = Annotated[str, Field(max_length=10_000)]
Version = Annotated[int, Field(ge=1, le=2_147_483_646)]


class NewNote(RequestModel):
    title: Title
    body: Body


class NoteReplacement(RequestModel):
    version: Version
    title: Title
    body: Body


class NoteChanges(RequestModel):
    version: Version
    title: Title | None = None
    body: Body | None = None

    @model_validator(mode="after")
    def require_real_changes(self) -> "NoteChanges":
        changed = self.model_fields_set - {"version"}
        if not changed:
            raise ValueError("send at least one field to change")
        if any(getattr(self, name) is None for name in changed):
            raise ValueError("a field that is sent cannot be null")
        return self


class NoteArchival(RequestModel):
    version: Version


class NoteView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    body: str
    status: str
    version: int
    created_at: datetime
    updated_at: datetime


class NotePage(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    items: list[NoteView]
    next_cursor: str | None


@router.post("", status_code=201, response_model=NoteView)
def write_note(sent: NewNote, writes: Writes) -> Any:
    command = WriteNote(sent.title, sent.body)
    return writes.run(
        lambda uow: NoteView.model_validate(note_commands(uow).write(command)), status_code=201
    )


@router.get("", response_model=NotePage)
def list_notes(context: CurrentContext, queries: Queries, paging: Paging) -> Any:
    return queries.page(context.actor, paging)


@router.get("/{note_id}", response_model=NoteView)
def read_note(note_id: UUID, context: CurrentContext, queries: Queries) -> Any:
    return queries.one(context.actor, note_id)


@router.put("/{note_id}", response_model=NoteView)
def replace_note(note_id: UUID, sent: NoteReplacement, writes: Writes) -> Any:
    command = ReviseNote(note_id, sent.version, sent.title, sent.body)
    return writes.run(lambda uow: NoteView.model_validate(note_commands(uow).revise(command)))


@router.patch("/{note_id}", response_model=NoteView)
def change_note(note_id: UUID, sent: NoteChanges, writes: Writes) -> Any:
    command = ReviseNote(note_id, sent.version, sent.title, sent.body)
    return writes.run(lambda uow: NoteView.model_validate(note_commands(uow).revise(command)))


@router.post("/{note_id}/archive", response_model=NoteView)
def archive_note(note_id: UUID, sent: NoteArchival, writes: Writes) -> Any:
    command = ArchiveNote(note_id, sent.version)
    return writes.run(lambda uow: NoteView.model_validate(note_commands(uow).archive(command)))
