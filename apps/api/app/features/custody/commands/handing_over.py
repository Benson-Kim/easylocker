from collections.abc import Callable
from uuid import UUID, uuid4

from app.features.custody.domain.exception import CustodyException
from app.features.custody.domain.note import NoteKind, TaskNote
from app.features.custody.policy import CustodyPolicy
from app.features.custody.ports import Colleagues, Exceptions, TaskNotes
from app.shared.errors import NotFound, StaleVersion, Unauthenticated
from app.shared.ports import AuditRecord, AuditTrail, Subject
from app.shared.request_context import RequestContext
from app.shared.typed_words import refuse_numbers_in


class HandingOver:
    """A task goes to another person of support, or back to all of them. Whoever may decide about
    tasks can do it for a colleague too, because people fall ill in the middle of one."""

    def __init__(
        self,
        context: RequestContext,
        exceptions: Exceptions,
        notes: TaskNotes,
        colleagues: Colleagues,
        audit: AuditTrail,
        policy: CustodyPolicy,
        require_free_of: Callable[[CustodyException, UUID], None],
    ) -> None:
        self._context = context
        self._exceptions = exceptions
        self._notes = notes
        self._colleagues = colleagues
        self._audit = audit
        self._policy = policy
        self._require_free_of = require_free_of

    def permit(self) -> None:
        self._policy.resolve_exceptions(self._context.actor)

    def give(self, exception_id: UUID, version: int, to: UUID, note: str) -> None:
        self.permit()
        refuse_numbers_in(note)
        found = self._locked(exception_id, version)
        if to not in self._colleagues.who_decide():
            raise NotFound("Nobody of support has this id.", code="colleague_not_found")
        self._require_free_of(found, to)
        found.hand_over(to, self._context.now())
        self._saved(found, version, NoteKind.HANDED_OVER, note, to)

    def put_down(self, exception_id: UUID, version: int, note: str) -> None:
        self.permit()
        refuse_numbers_in(note)
        found = self._locked(exception_id, version)
        found.put_down(self._context.now())
        self._saved(found, version, NoteKind.PUT_DOWN, note, None)

    def _locked(self, exception_id: UUID, version: int) -> CustodyException:
        found = self._exceptions.lock(exception_id)
        if found is None:
            raise NotFound("Exception not found.")
        if found.version != version:
            raise StaleVersion
        return found

    def _saved(
        self, found: CustodyException, before: int, kind: NoteKind, text: str, to: UUID | None
    ) -> None:
        actor = self._context.actor
        if actor.id is None:
            raise Unauthenticated
        self._exceptions.save(found, before)
        self._notes.add(TaskNote(uuid4(), found.id, kind, text, actor.id, to, self._context.now()))
        self._audit.record(
            AuditRecord(
                f"custody_exception.{kind.value}",
                Subject("custody_exception", found.id),
                {**found.snapshot(), "to_person": str(to) if to else None},
                version=found.version,
            )
        )
