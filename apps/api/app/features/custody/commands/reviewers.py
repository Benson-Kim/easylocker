from uuid import UUID

from app.features.custody.ports import Exceptions
from app.shared.ports import AuditRecord, AuditTrail, Subject
from app.shared.request_context import RequestContext


class ReviewersWhoLeft:
    """What somebody of support had taken up goes back to the others when their role ends. Else it
    would look taken for ever."""

    def __init__(self, context: RequestContext, exceptions: Exceptions, audit: AuditTrail) -> None:
        self._context = context
        self._exceptions = exceptions
        self._audit = audit

    def put_down(self, person_id: UUID) -> int:
        found = self._exceptions.lock_reviewed_by(person_id)
        for exception in found:
            before = exception.version
            exception.put_down(self._context.now())
            self._exceptions.save(exception, before)
            self._audit.record(
                AuditRecord(
                    "custody_exception.put_down",
                    Subject("custody_exception", exception.id),
                    {**exception.snapshot(), "was_with": str(person_id)},
                    version=exception.version,
                )
            )
        return len(found)
