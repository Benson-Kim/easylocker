"""Stand-ins for whoever sends messages. They open each code at once, as the sender would, and hand
it to the people of a test."""

from collections.abc import Callable
from datetime import datetime
from typing import Any, Protocol
from uuid import UUID

from app.features.access_grants.ports import CodeMessage
from app.features.access_grants.wiring import AccessGrantTools, delivering
from app.features.identity.domain.notices import Notice
from app.features.identity.ports import Codes
from app.features.identity.wiring import code_commands, phone_of
from app.shared.uow import UnitOfWork


class CodeInbox(Protocol):
    def send(self, message: CodeMessage, *, message_id: UUID) -> None: ...

    def tell_locked(self, parcel_id: UUID, *, message_id: UUID) -> None: ...


class OpenedCodes:
    def __init__(self, uow: UnitOfWork, tools: AccessGrantTools, inbox: CodeInbox) -> None:
        self._uow = uow
        self._tools = tools
        self._inbox = inbox

    def code_ready(self, grant_id: UUID, *, event_id: UUID) -> None:
        ready = delivering(self._uow, self._tools).message_for(grant_id)
        if ready is not None:
            self._inbox.send(ready, message_id=event_id)

    def bundle_ready(self, bundle: UUID, *, event_id: UUID) -> None:
        ready = delivering(self._uow, self._tools).message_for_bundle(bundle)
        if ready is not None:
            self._inbox.send(ready, message_id=event_id)

    def locked(self, parcel_id: UUID, *, event_id: UUID) -> None:
        self._inbox.tell_locked(parcel_id, message_id=event_id)


def opened_for(tools: AccessGrantTools, inbox: CodeInbox) -> Callable[[UnitOfWork], OpenedCodes]:
    return lambda uow: OpenedCodes(uow, tools, inbox)


class OpenedSignIn:
    """`outbox` has a list of codes and one of notices."""

    def __init__(self, uow: UnitOfWork, codes: Codes, outbox: Any) -> None:
        self._uow = uow
        self._codes = codes
        self._outbox = outbox

    def code_asked(self, user_id: UUID, requested_at: datetime, *, event_id: UUID) -> None:
        issued = code_commands(self._uow, self._codes).issue(user_id, requested_at)
        if issued is not None:
            self._outbox.sent.append(issued)

    def notice_due(self, user_id: UUID, notice: Notice, *, event_id: UUID) -> None:
        phone = phone_of(self._uow, user_id)
        if phone is not None:
            self._outbox.notices.append((phone.reveal(), notice))


class NobodyIsTold:
    """Of a place that was given up, a refusal, and whatever else is news about a parcel."""

    def place_lost(self, notice: Any, *, event_id: UUID) -> None:
        return None

    refused = put_back = sealed = place_news = more_time = place_lost
