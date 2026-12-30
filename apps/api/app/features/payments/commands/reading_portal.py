import hashlib
from dataclasses import dataclass, field
from datetime import date
from uuid import UUID, uuid4

from app.features.payments.commands import refusals
from app.features.payments.domain.matching import day_of, month_after
from app.features.payments.domain.portal import PortalFileError, PortalProblem, read_statement
from app.features.payments.policy import PaymentPolicy
from app.features.payments.ports import Matches, PortalStatements
from app.shared.ports import AuditRecord, AuditTrail, Subject
from app.shared.request_context import RequestContext


@dataclass(frozen=True)
class PortalFile:
    first: date
    text: str = field(repr=False)


class ReadingPortal:
    """Takes the statement of the portal for one month. It is the only place where a reversal shows
    that nobody wrote down. It pays nothing, places nothing and gives nothing back."""

    def __init__(
        self,
        context: RequestContext,
        policy: PaymentPolicy,
        statements: PortalStatements,
        matches: Matches,
        audit: AuditTrail,
        provider: str,
        shortcode: str | None,
    ) -> None:
        self._context = context
        self._policy = policy
        self._statements = statements
        self._matches = matches
        self._audit = audit
        self._provider = provider
        self._shortcode = shortcode

    def permit(self) -> None:
        self._policy.settle(self._context.actor)

    def take(self, file: PortalFile) -> UUID:
        self.permit()
        after = month_after(file.first)
        if file.first > day_of(self._context.now()):
            raise refusals.portal_file(PortalProblem.WRONG_MONTH, ())
        try:
            statement = read_statement(file.text, file.first, after, self._shortcode)
        except PortalFileError as problem:
            raise refusals.portal_file(problem.problem, problem.rows) from None
        now, statement_id = self._context.now(), uuid4()
        if statement.ends_at > now:
            raise refusals.portal_file(PortalProblem.WRONG_MONTH, ())
        digest = hashlib.sha256(file.text.encode()).hexdigest()
        self._statements.hold(self._provider)
        before = self._statements.with_digest(self._provider, digest)
        if before is not None:
            return before
        if self._statements.contradicts(self._provider, statement.lines):
            raise refusals.portal_file_differs()
        self._statements.add(
            statement_id, self._provider, file.first, digest, statement, self._context.actor.id
        )
        found = self._matches.match_portal(statement_id, self._provider)
        facts = {
            "month": f"{file.first:%Y-%m}",
            "sha256": digest,
            "rows": len(statement.lines),
            "is_unbroken": statement.is_unbroken,
            "differences": found,
        }
        subject = Subject("portal_statement", statement_id)
        self._audit.record(AuditRecord("portal_statement.read", subject, facts))
        return statement_id
