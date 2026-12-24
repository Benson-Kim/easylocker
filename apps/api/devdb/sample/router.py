from datetime import datetime
from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, Header
from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.shared.errors import Unauthenticated
from app.shared.http.batches import EventBatch, EventOutcome
from app.shared.http.dependencies import CurrentKernel, Paging, RequestModel
from app.shared.http.reads import SignedInReads
from app.shared.http.views import ReadView
from app.shared.http.writes import (
    AnonymousWrites,
    EventIntake,
    Latest,
    Permit,
    Replay,
    SignedInWrites,
    event_intake_from,
    replays,
)
from app.shared.ports import Subject
from app.shared.request_context import Actor
from app.shared.secret import Secret
from devdb.sample.commands import ArchiveNote, ReviseNote, UnsealNote, WriteNote
from devdb.sample.wiring import check_device, note_commands, note_queries, submission_commands

router = APIRouter(prefix="/notes", tags=["notes"])

Title = Annotated[str, Field(min_length=1, max_length=200)]
Body = Annotated[str, Field(max_length=10_000)]
Version = Annotated[int, Field(ge=1, le=2_147_483_646, strict=True)]
Passphrase = Annotated[str, Field(min_length=4, max_length=64)]


class NewNote(RequestModel):
    title: Title
    body: Body
    passphrase: Passphrase | None = None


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


class Guess(RequestModel):
    passphrase: Passphrase


class NoteItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    body: str
    status: str
    version: int
    created_at: datetime
    updated_at: datetime


class NoteView(NoteItem, ReadView):
    pass


class NotePage(ReadView):
    model_config = ConfigDict(from_attributes=True)

    items: list[NoteItem]
    next_cursor: str | None


class NewReading(RequestModel):
    sequence: Annotated[int, Field(ge=1, strict=True)]
    text: Body


class ReadingView(BaseModel):
    accepted: bool


class ReadingBatch(RequestModel):
    readings: EventBatch[NewReading]


class ReadingResult(BaseModel):
    sequence: int
    outcome: EventOutcome


class ReadingResults(BaseModel):
    results: list[ReadingResult]


class Suggestion(RequestModel):
    text: Annotated[str, Field(min_length=1, max_length=500)]


class SuggestionReceipt(BaseModel):
    id: UUID
    follow_up_token: str


def sample_device(
    kernel: CurrentKernel, x_sample_device: Annotated[UUID | None, Header()] = None
) -> Actor:
    if x_sample_device is None:
        raise Unauthenticated
    kernel.read(lambda session: check_device(session, x_sample_device))
    return Actor.device(x_sample_device, None)


DeviceIntake = Annotated[EventIntake, Depends(event_intake_from(sample_device))]


def may_work_on(note_id: UUID | None = None) -> Permit:
    return lambda uow: note_commands(uow).permit(note_id)


def latest_note(actor: Actor, note_id: UUID) -> Latest:
    return Latest(
        Subject("note", note_id), lambda session: note_queries(session).one(actor, note_id)
    )


@router.post("", status_code=201, response_model=NoteView)
def write_note(sent: NewNote, writes: SignedInWrites) -> Any:
    passphrase = Secret(sent.passphrase) if sent.passphrase else None
    command = WriteNote(sent.title, sent.body, passphrase)
    return writes.run(
        lambda uow: note_commands(uow).write(command),
        permit=may_work_on(),
        view=NoteView,
        status_code=201,
    )


@router.post("/suggestions", status_code=201, response_model=SuggestionReceipt)
@replays(Replay.withheld())
def suggest(sent: Suggestion, writes: AnonymousWrites) -> Any:
    def receipt(suggestion_id: UUID) -> SuggestionReceipt:
        return SuggestionReceipt(id=suggestion_id, follow_up_token=f"follow-{suggestion_id.hex}")

    return writes.run(
        lambda uow: receipt(submission_commands(uow).suggest(sent.text)),
        view=SuggestionReceipt,
        status_code=201,
    )


@router.post("/readings", response_model=ReadingView)
def take_reading(sent: NewReading, intake: DeviceIntake) -> Any:
    accepted = intake.apply(
        lambda uow: submission_commands(uow).record_reading(sent.sequence, sent.text)
    )
    return intake.answer({"accepted": accepted}, view=ReadingView)


@router.post("/readings/batch", response_model=ReadingResults)
def take_readings(sent: ReadingBatch, intake: DeviceIntake) -> Any:
    results = intake.apply_each(
        sent.readings,
        lambda uow, reading: submission_commands(uow).record_reading(
            reading.sequence, reading.text
        ),
        lambda uow, reading, reason: submission_commands(uow).quarantine_reading(
            reading.sequence, reading.text, reason
        ),
    )
    answers = [
        {"sequence": reading.sequence, "outcome": result.outcome}
        for reading, result in zip(sent.readings, results, strict=True)
    ]
    return intake.answer({"results": answers}, view=ReadingResults)


@router.get("", response_model=NotePage)
def list_notes(reads: SignedInReads, paging: Paging) -> Any:
    actor = reads.context.actor
    return reads.run(lambda session: note_queries(session).page(actor, paging), view=NotePage)


@router.get("/{note_id}", response_model=NoteView)
def read_note(note_id: UUID, reads: SignedInReads) -> Any:
    actor = reads.context.actor
    return reads.run(lambda session: note_queries(session).one(actor, note_id), view=NoteView)


@router.put("/{note_id}", response_model=NoteView)
def replace_note(note_id: UUID, sent: NoteReplacement, writes: SignedInWrites) -> Any:
    command = ReviseNote(note_id, sent.version, sent.title, sent.body)
    return writes.run(
        lambda uow: note_commands(uow).revise(command),
        permit=may_work_on(note_id),
        view=NoteView,
        latest=latest_note(writes.context.actor, note_id),
    )


@router.patch("/{note_id}", response_model=NoteView)
def change_note(note_id: UUID, sent: NoteChanges, writes: SignedInWrites) -> Any:
    command = ReviseNote(note_id, sent.version, sent.title, sent.body)
    return writes.run(
        lambda uow: note_commands(uow).revise(command),
        permit=may_work_on(note_id),
        view=NoteView,
        latest=latest_note(writes.context.actor, note_id),
    )


@router.post("/{note_id}/archive", response_model=NoteView)
def archive_note(note_id: UUID, sent: NoteArchival, writes: SignedInWrites) -> Any:
    command = ArchiveNote(note_id, sent.version)
    return writes.run(
        lambda uow: note_commands(uow).archive(command),
        permit=may_work_on(note_id),
        view=NoteView,
        latest=latest_note(writes.context.actor, note_id),
    )


@router.post("/{note_id}/unseal", response_model=NoteView)
@replays(
    Replay.rebuilt(
        keep=lambda note: {"note_id": str(note.id)},
        load=lambda uow, kept: note_queries(uow.session).one(
            uow.context.actor, UUID(kept["note_id"])
        ),
    )
)
def unseal_note(note_id: UUID, sent: Guess, writes: SignedInWrites) -> Any:
    command = UnsealNote(note_id, Secret(sent.passphrase))
    return writes.run(
        lambda uow: note_commands(uow).unseal(command),
        permit=may_work_on(note_id),
        view=NoteView,
    )
