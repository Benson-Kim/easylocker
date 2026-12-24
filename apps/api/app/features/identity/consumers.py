from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from functools import lru_cache

from app.features.identity.adapters.code_senders import ConsoleCodeSender
from app.features.identity.adapters.secrets import KeyedCodes
from app.features.identity.domain.login_code import VALID_FOR
from app.features.identity.domain.notices import Notice
from app.features.identity.events import NOTICE_DUE, SIGN_IN_CODE_REQUESTED
from app.features.identity.ports import Codes, CodeSender, NoticeSender
from app.features.identity.wiring import code_commands, phone_of
from app.shared.consumers import Consumer, Lane, Message, PermanentFailure, Work
from app.shared.retry import RetryPolicy
from app.shared.settings import CodeSettings


class NoCodeSender(Exception):
    """A deployment error: people could ask for codes, and none would arrive."""


@dataclass(frozen=True)
class CodeDelivery:
    codes: Codes
    sender: CodeSender


def refuse_without_a_provider(environment: str, in_development: bool) -> None:
    if not in_development:
        raise NoCodeSender(f"no message provider is set up for {environment}")


@lru_cache
def delivery_from_settings() -> CodeDelivery:
    settings = CodeSettings()
    refuse_without_a_provider(settings.environment, settings.in_development)
    return CodeDelivery(KeyedCodes(settings.login_code_key_ring), ConsoleCodeSender())


def sign_in_code_consumer(
    delivery: Callable[[], CodeDelivery] = delivery_from_settings,
) -> Consumer:
    def send_code(message: Message, work: Work) -> None:
        """A redelivery makes a new code, which replaces the one that may have been sent."""
        if message.subject is None:
            raise PermanentFailure("a code request names its user")
        tools = delivery()
        requested_at = datetime.fromisoformat(message.payload["requested_at"])
        with work.unit_of_work() as uow:
            issued = code_commands(uow, tools.codes).issue(message.subject.id, requested_at)
        if issued is not None:
            tools.sender.send(issued, message_id=message.id, timeout=work.time_left())

    return Consumer(
        "identity.sign_in_code",
        (SIGN_IN_CODE_REQUESTED,),
        send_code,
        lane=Lane.CODE,
        retry=RetryPolicy(give_up_after=VALID_FOR, min_attempts=1),
        prepare=delivery,
    )


@lru_cache
def notice_sender_from_settings() -> NoticeSender:
    settings = CodeSettings()
    refuse_without_a_provider(settings.environment, settings.in_development)
    return ConsoleCodeSender()


def notice_consumer(sender: Callable[[], NoticeSender] = notice_sender_from_settings) -> Consumer:
    def send_notice(message: Message, work: Work) -> None:
        if message.subject is None:
            raise PermanentFailure("a notice names its user")
        with work.unit_of_work() as uow:
            phone = phone_of(uow, message.subject.id)
        if phone is not None:
            notice = Notice(message.payload["notice"])
            sender().send_notice(phone, notice, message_id=message.id, timeout=work.time_left())

    return Consumer(
        "identity.notice",
        (NOTICE_DUE,),
        send_notice,
        lane=Lane.CODE,
        max_threads=1,
        prepare=sender,
    )
