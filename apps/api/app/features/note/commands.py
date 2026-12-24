from dataclasses import dataclass
from uuid import UUID, uuid4

from app.features.note.domain import Note
from app.features.note.policy import NotePolicy
from app.features.note.ports import Notes
from app.shared.ports import AuditRecord, AuditTrail, Outbox
from app.shared.request_context import RequestContext


@dataclass(frozen=True)
class WriteNote:
    title: str
    body: str


@dataclass(frozen=True)
class ReviseNote:
    note_id: UUID
    version: int
    title: str | None = None
    body: str | None = None


@dataclass(frozen=True)
class ArchiveNote:
    note_id: UUID
    version: int


class NoteCommands:
    def __init__(
        self,
        context: RequestContext,
        notes: Notes,
        audit: AuditTrail,
        outbox: Outbox,
        policy: NotePolicy,
    ) -> None:
        self._context = context
        self._notes = notes
        self._audit = audit
        self._outbox = outbox
        self._policy = policy

    def write(self, command: WriteNote) -> Note:
        note = Note.write(
            uuid4(),
            self._context.actor.organisation_id,
            command.title,
            command.body,
            self._context.now(),
        )
        self._notes.add(note)
        self._record("note.written", note)
        return note

    def revise(self, command: ReviseNote) -> Note:
        note = self._load(command.note_id)
        note.revise(command.version, self._context.now(), command.title, command.body)
        self._notes.save(note, command.version)
        self._record("note.revised", note)
        return note

    def archive(self, command: ArchiveNote) -> Note:
        note = self._load(command.note_id)
        note.archive(command.version, self._context.now())
        self._notes.save(note, command.version)
        self._record("note.archived", note)
        return note

    def _load(self, note_id: UUID) -> Note:
        actor = self._context.actor
        return self._policy.ensure_may_access(
            actor, self._notes.find(actor.organisation_id, note_id)
        )

    def _record(self, action: str, note: Note) -> None:
        self._audit.record(AuditRecord(action, "note", note.id, note.snapshot()))
        self._outbox.enqueue(action, {"note_id": str(note.id), "version": note.version})
