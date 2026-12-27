from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any
from uuid import UUID

from app.features.messages.domain.kinds import CODES, Kind
from app.features.messages.domain.message import About, OutgoingMessage
from app.features.messages.events import CODE_DUE, MESSAGE_DUE
from app.features.messages.ports import Messages, RulesInForce
from app.shared.ports import Outbox, Subject
from app.shared.request_context import RequestContext

CALLER_TRIES_FOR = timedelta(minutes=70)
"""Longer than any caller goes on by itself. Then the worker sends the message, or drops it when
it is not true any more."""


@dataclass(frozen=True)
class Draft:
    """`key` says what this message is, so that asking for it twice sends it once."""

    key: str
    kind: Kind
    about: About
    fields: Mapping[str, Any] = field(default_factory=dict, repr=False)


SAME_REQUEST = timedelta(minutes=2)
"""Asked for again so soon, a code that is on its way is not sent twice."""


class Telling:
    """Writes a message down. It leaves after the transaction has committed."""

    def __init__(
        self, context: RequestContext, messages: Messages, outbox: Outbox, rules: RulesInForce
    ) -> None:
        self._context = context
        self._messages = messages
        self._outbox = outbox
        self._rules = rules

    def tell(self, draft: Draft, *, caller_sends: bool = False) -> UUID | None:
        """The new message, or None when it was asked for before. `caller_sends` is for a caller
        that has to know at once whether a provider took it."""
        now = self._context.now()
        message = OutgoingMessage.of(
            draft.key,
            draft.kind,
            draft.about,
            self._rules.at(now).language,
            now,
            now,
            draft.fields,
        )
        if not self._messages.add(message):
            return None
        send_due(self._outbox, message, now + CALLER_TRIES_FOR if caller_sends else None)
        return message.id

    def tell_code(self, kind: Kind, about: About, event_id: UUID, *, first_only: bool) -> bool:
        """The first message with this code has a key of its own, so two causes at once send it
        once. A later wish is one more message with the same code."""
        if about.grant_id is None:
            raise ValueError("a message with a code names its grant")
        before = self._messages.newest_for_grant(about.grant_id, about.person_id)
        key = f"code:{about.grant_id}:{about.person_id or 'recipient'}"
        if before is not None:
            soon = self._context.now() - before.created_at < SAME_REQUEST
            if first_only or before.is_waiting or (soon and not before.has_failed):
                return False
            key = f"{key}:{event_id}"
        return self.tell(Draft(key, kind, about)) is not None

    def asked_before(self, key: str) -> UUID | None:
        message = self._messages.with_key(key)
        return message.id if message else None


def send_due(outbox: Outbox, message: OutgoingMessage, at: datetime | None = None) -> None:
    topic = CODE_DUE if message.kind in CODES else MESSAGE_DUE
    outbox.enqueue(topic, {}, subject=Subject("message", message.id), available_at=at)
