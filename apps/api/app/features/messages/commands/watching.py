from dataclasses import dataclass
from datetime import datetime

from app.features.messages.ports import Messages, Outages, RulesInForce
from app.shared.request_context import RequestContext


@dataclass(frozen=True)
class OutageNews:
    began_at: datetime
    is_over: bool


class Watching:
    """Notices when nothing gets out any more, so that a person hears of it."""

    def __init__(
        self,
        context: RequestContext,
        messages: Messages,
        outages: Outages,
        rules: RulesInForce,
    ) -> None:
        self._context = context
        self._messages = messages
        self._outages = outages
        self._rules = rules

    def look(self) -> OutageNews | None:
        """Only what changed since the last look."""
        now = self._context.now()
        since = self._messages.stuck_since(now - self._rules.at(now).alarm_after)
        if since is not None:
            return OutageNews(since, is_over=False) if self._outages.begin(since, now) else None
        began_at = self._outages.end(now)
        return OutageNews(began_at, is_over=True) if began_at else None
