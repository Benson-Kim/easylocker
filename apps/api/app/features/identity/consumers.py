from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from functools import lru_cache

from app.features.identity.adapters.code_senders import ConsoleCodeSender
from app.features.identity.adapters.secrets import KeyedCodes
from app.features.identity.domain.login_code import VALID_FOR
from app.features.identity.events import SIGN_IN_CODE_REQUESTED
from app.features.identity.ports import Codes, CodeSender
from app.features.identity.wiring import code_commands
from app.shared.consumers import Consumer, Lane, Message, PermanentFailure, Work
from app.shared.retry import RetryPolicy
from app.shared.settings import CodeSettings


class NoCodeSender(Exception):
    """A deployment error: people could ask for codes, and none would arrive."""


@dataclass(frozen=True)
class CodeDelivery:
    codes: Codes
    sender: CodeSender


@lru_cache
def delivery_from_settings() -> CodeDelivery:
    settings = CodeSettings()
    if not settings.in_development:
        raise NoCodeSender(f"no message provider is set up for {settings.environment}")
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
