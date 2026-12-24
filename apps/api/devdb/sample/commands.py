from dataclasses import dataclass
from uuid import UUID, uuid4

from app.shared.errors import Forbidden, NotFound
from app.shared.outcomes import Refused
from app.shared.ports import AuditRecord, AuditTrail, Outbox, Subject, Topic
from app.shared.request_context import RequestContext
from app.shared.scope import Scope
from app.shared.secret import Secret
from devdb.sample.domain import Note
from devdb.sample.events import NOTE_ARCHIVED, NOTE_REVISED, NOTE_WRITTEN
from devdb.sample.policy import NotePolicy
from devdb.sample.ports import Notes, Reading, Readings, Suggestions


@dataclass(frozen=True)
class WriteNote:
    title: str
    body: str
    passphrase: Secret | None = None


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


@dataclass(frozen=True)
class UnsealNote:
    note_id: UUID
    guess: Secret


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

    def permit(self, note_id: UUID | None = None) -> None:
        """Raises unless the actor may work on notes, and on this one when it is named."""
        scope = self._scope()
        if note_id is not None and self._notes.find(scope, note_id) is None:
            raise NotFound("Note not found.")

    def write(self, command: WriteNote) -> Note:
        organisation_id = self._scope().organisation_id
        if organisation_id is None:
            raise Forbidden("A note needs an organisation.")
        now = self._context.now()
        note = Note.write(
            uuid4(), organisation_id, command.title, command.body, now, command.passphrase
        )
        self._notes.add(note)
        self._record(NOTE_WRITTEN, note)
        return note

    def revise(self, command: ReviseNote) -> Note:
        note = self._load_locked(command.note_id)
        note.revise(command.version, self._context.now(), command.title, command.body)
        self._notes.save(self._scope(), note, command.version)
        self._record(NOTE_REVISED, note)
        return note

    def archive(self, command: ArchiveNote) -> Note:
        note = self._load_locked(command.note_id)
        note.archive(command.version, self._context.now())
        self._notes.save(self._scope(), note, command.version)
        self._record(NOTE_ARCHIVED, note)
        return note

    def unseal(self, command: UnsealNote) -> Note | Refused:
        note = self._load_locked(command.note_id)
        before = note.version
        opened = note.unseal(command.guess, self._context.now())
        self._notes.save(self._scope(), note, before)
        action = "note.unsealed" if opened else "note.unseal_refused"
        subject = Subject("note", note.id)
        self._audit.record(AuditRecord(action, subject, note.snapshot(), version=note.version))
        return note if opened else Refused(Forbidden("That is not right.", code="wrong_guess"))

    def _scope(self) -> Scope:
        return self._policy.scope(self._context.actor)

    def _load_locked(self, note_id: UUID) -> Note:
        note = self._notes.find_locked(self._scope(), note_id)
        if note is None:
            raise NotFound("Note not found.")
        return note

    def _record(self, topic: Topic, note: Note) -> None:
        subject = Subject("note", note.id)
        self._audit.record(AuditRecord(topic.name, subject, note.snapshot(), version=note.version))
        self._outbox.enqueue(topic, {"version": note.version}, subject=subject)


class SubmissionCommands:
    """Writes by senders who are not signed in."""

    def __init__(
        self,
        context: RequestContext,
        readings: Readings,
        suggestions: Suggestions,
        audit: AuditTrail,
    ) -> None:
        self._context = context
        self._readings = readings
        self._suggestions = suggestions
        self._audit = audit

    def record_reading(self, sequence: int, text: str) -> bool:
        """False when the device repeats a reading. The first copy stands."""
        reading = self._reading(sequence, text)
        added = self._readings.add(reading)
        if added:
            self._note("note.reading", reading)
        return added

    def quarantine_reading(self, sequence: int, text: str, reason: str) -> None:
        reading = self._reading(sequence, text)
        self._readings.quarantine(reading, reason)
        self._note("note.reading_quarantined", reading)

    def _reading(self, sequence: int, text: str) -> Reading:
        device_id = self._context.actor.id
        if device_id is None:
            raise Forbidden
        return Reading(device_id, sequence, text, self._context.now())

    def _note(self, action: str, reading: Reading) -> None:
        subject = Subject("device", reading.device_id)
        self._audit.record(AuditRecord(action, subject, {"sequence": reading.sequence}))

    def suggest(self, text: str) -> UUID:
        suggestion_id = uuid4()
        self._suggestions.add(suggestion_id, text, self._context.now())
        subject = Subject("note_suggestion", suggestion_id)
        self._audit.record(AuditRecord("note.suggested", subject, {}))
        return suggestion_id
