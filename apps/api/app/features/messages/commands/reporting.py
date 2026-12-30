from datetime import timedelta
from uuid import UUID

from app.features.messages.commands.outcomes import Outcomes
from app.features.messages.commands.telling import send_due
from app.features.messages.domain.message import AttemptStatus, Report
from app.features.messages.ports import EarlyReports, Messages, Routes, RulesInForce
from app.shared.ports import Outbox
from app.shared.request_context import RequestContext

EARLY_REPORTS_KEPT_FOR = timedelta(days=3)


class Reporting:
    def __init__(
        self,
        context: RequestContext,
        messages: Messages,
        early: EarlyReports,
        routes: Routes,
        rules: RulesInForce,
        outbox: Outbox,
        outcomes: Outcomes,
    ) -> None:
        self._context = context
        self._messages = messages
        self._early = early
        self._routes = routes
        self._rules = rules
        self._outbox = outbox
        self._outcomes = outcomes

    def take(self, provider: str, report: Report) -> bool:
        """Whether it said something new. A report about a message we do not know is kept: it may
        have overtaken the provider's answer."""
        now = self._context.now()
        found = self._messages.with_reference(provider, report.reference)
        if found is None:
            self._early.keep(provider, report, now)
            return False
        message, attempt_id = found
        before = message.version
        changed = self._outcomes.report(message, attempt_id, report, now)
        if message.version != before:
            self._messages.save(message, before)
        return changed

    def awaited(self, message_id: UUID, attempt_id: UUID) -> tuple[str, str | None] | None:
        """The provider and its reference while the report is still missing."""
        message = self._messages.lock(message_id)
        if message is None:
            return None
        attempt = message.attempt(attempt_id)
        if attempt.status is not AttemptStatus.ACCEPTED:
            return None
        return attempt.provider, attempt.reference

    def missing(self, message_id: UUID, attempt_id: UUID) -> None:
        """The time is over. Another provider sends the message, and this one is judged by its
        latest messages."""
        now = self._context.now()
        message = self._messages.lock(message_id)
        if message is None:
            return
        before = message.version
        if not message.report_missing(attempt_id, now):
            return
        self._messages.save(message, before)
        if message.is_waiting:
            send_due(self._outbox, message)
        self._judge(message.attempt(attempt_id).provider)

    def _judge(self, provider: str) -> None:
        now = self._context.now()
        due_before = now - self._rules.at(now).patience.for_codes
        arrived, judged = self._messages.arrived_of_latest(provider, due_before=due_before)
        route = self._routes.lock(provider)
        if route.judge(arrived, judged, now):
            self._routes.save(route, now)

    def gave_up(self, message_id: UUID) -> None:
        """Nobody took it for as long as it was worth trying."""
        message = self._messages.lock(message_id)
        if message is None or not message.is_waiting:
            return
        before = message.version
        self._outcomes.give_up(message, self._context.now())
        self._messages.save(message, before)

    def forget_early_reports(self) -> int:
        return self._early.forget_before(self._context.now() - EARLY_REPORTS_KEPT_FOR)
