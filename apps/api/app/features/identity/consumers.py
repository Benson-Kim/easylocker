from collections.abc import Callable
from datetime import datetime

from app.features.identity.domain.notices import Notice
from app.features.identity.events import NOTICE_DUE, SIGN_IN_CODE_REQUESTED
from app.features.identity.ports import CodeSender, NoticeSender
from app.shared.consumers import Consumer, Lane, Message, PermanentFailure, Work
from app.shared.uow import UnitOfWork


def sign_in_code_consumer(sender: Callable[[UnitOfWork], CodeSender]) -> Consumer:
    def send_code(message: Message, work: Work) -> None:
        if message.subject is None:
            raise PermanentFailure("a code request names its user")
        requested_at = datetime.fromisoformat(message.payload["requested_at"])
        with work.unit_of_work() as uow:
            sender(uow).code_asked(message.subject.id, requested_at, event_id=message.id)

    return Consumer("identity.sign_in_code", (SIGN_IN_CODE_REQUESTED,), send_code, lane=Lane.CODE)


def notice_consumer(sender: Callable[[UnitOfWork], NoticeSender]) -> Consumer:
    def send_notice(message: Message, work: Work) -> None:
        if message.subject is None:
            raise PermanentFailure("a notice names its user")
        notice = Notice(message.payload["notice"])
        with work.unit_of_work() as uow:
            sender(uow).notice_due(message.subject.id, notice, event_id=message.id)

    return Consumer("identity.notice", (NOTICE_DUE,), send_notice, lane=Lane.CODE, max_threads=1)
