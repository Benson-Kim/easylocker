from datetime import datetime, timedelta
from uuid import UUID

from app.features.messages.commands.telling import send_due
from app.features.messages.domain.failure import Unsent
from app.features.messages.domain.kinds import Kind
from app.features.messages.domain.message import MessageStatus, OutgoingMessage, Report
from app.features.messages.events import HEARD_LATE, NOT_TOLD
from app.features.messages.ports import RulesInForce
from app.shared.ports import Outbox, Subject

LATE_AFTER = timedelta(minutes=30)
STARTS_THE_TIME = frozenset({Kind.CODE_AT_SHOP, Kind.CODE_REPLACED})
"""The recipient can only collect what they have a code for."""


ONLY_WHILE_THEY_WAIT = frozenset({Kind.PHONE_CHECK})
"""Whoever asked sits at the page, which says what to do. A task would come too late, and anybody
at the page could make many."""


class Outcomes:
    """What follows when a message arrived, or when it did not."""

    def __init__(self, outbox: Outbox, rules: RulesInForce) -> None:
        self._outbox = outbox
        self._rules = rules

    def report(
        self, message: OutgoingMessage, attempt_id: UUID, report: Report, now: datetime
    ) -> bool:
        was_delivered = message.status is MessageStatus.DELIVERED
        if not message.reported(attempt_id, report, now):
            return False
        if message.is_waiting:
            send_due(self._outbox, message)
        elif message.status is MessageStatus.DELIVERED and not was_delivered:
            self._arrived(message, now)
        return True

    def _arrived(self, message: OutgoingMessage, now: datetime) -> None:
        parcel_id = message.about.parcel_id
        if parcel_id is None or message.kind not in STARTS_THE_TIME:
            return
        if now - message.created_at >= LATE_AFTER:
            self._outbox.enqueue(HEARD_LATE, {}, subject=Subject("parcel", parcel_id))

    def give_up(
        self, message: OutgoingMessage, now: datetime, because: Unsent | None = None
    ) -> None:
        """Whether a text without a code arrived is not worth a person's time when nobody said
        that it did not."""
        message.give_up(now, because)
        if message.kind in ONLY_WHILE_THEY_WAIT:
            return
        unsure = message.status is MessageStatus.UNKNOWN and not message.holds_a_code
        if message.about.parcel_id is None or unsure:
            return
        rules = self._rules.at(now)
        due_at = rules.quiet.next_moment(now) + rules.take_over_within
        self._outbox.enqueue(
            NOT_TOLD,
            {"kind": message.kind.value, "due_at": due_at.isoformat()},
            subject=Subject("parcel", message.about.parcel_id),
        )
