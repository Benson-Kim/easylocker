from collections.abc import Callable
from dataclasses import dataclass
from datetime import timedelta
from functools import lru_cache

from app.features.access_grants.adapters import ConsoleCodeNotifier, GrantKeys
from app.features.access_grants.events import (
    CODE_LOCKED,
    CODE_READY,
    GRANTS_NEEDED,
    HAND_ON_READY,
)
from app.features.access_grants.ports import CodeNotifier
from app.features.access_grants.queries import locked_since
from app.features.access_grants.wiring import AccessGrantTools, delivering, issuing
from app.features.parcels.events import PARCEL_CHANGED
from app.shared.consumers import Consumer, Lane, Message, PermanentFailure, Work
from app.shared.retry import RetryPolicy
from app.shared.settings import CodeSettings

KEEP_SENDING_FOR = timedelta(hours=1)


class NoCodeNotifier(Exception):
    """A deployment error: codes would be made, and none would arrive."""


@dataclass(frozen=True)
class GrantDelivery:
    tools: AccessGrantTools
    notifier: CodeNotifier


@lru_cache
def delivery_from_settings() -> GrantDelivery:
    settings = CodeSettings()
    if not settings.in_development:
        raise NoCodeNotifier(f"no message provider is set up for {settings.environment}")
    return GrantDelivery(
        AccessGrantTools(GrantKeys(settings.grant_code_key_ring)), ConsoleCodeNotifier()
    )


def access_grant_consumers(
    delivery: Callable[[], GrantDelivery] = delivery_from_settings,
) -> list[Consumer]:
    def follow_parcel(message: Message, work: Work) -> None:
        if message.subject is None:
            raise PermanentFailure("a changed parcel is named")
        with work.unit_of_work() as uow:
            issuing(uow, delivery().tools).follow(message.subject.id)

    def send_code(message: Message, work: Work) -> None:
        """A redelivery sends the same code again, or nothing once it no longer opens."""
        if message.subject is None:
            raise PermanentFailure("a code to send names its grant")
        with work.unit_of_work() as uow:
            ready = delivering(uow, delivery().tools).message_for(message.subject.id)
        if ready is not None:
            delivery().notifier.send(ready, message_id=message.id, timeout=work.time_left())

    def send_bundle(message: Message, work: Work) -> None:
        if message.subject is None:
            raise PermanentFailure("parcels to hand on are named")
        with work.unit_of_work() as uow:
            ready = delivering(uow, delivery().tools).message_for_bundle(message.subject.id)
        if ready is not None:
            delivery().notifier.send(ready, message_id=message.id, timeout=work.time_left())

    def tell_locked(message: Message, work: Work) -> None:
        """Nothing is said once another code was made."""
        if message.subject is None:
            raise PermanentFailure("a locked code names its parcel")
        with work.unit_of_work() as uow:
            is_locked = locked_since(uow.session, message.subject.id) is not None
        if is_locked:
            delivery().notifier.tell_locked(
                message.subject.id, message_id=message.id, timeout=work.time_left()
            )

    return [
        Consumer(
            "access_grants.follow_parcel",
            (PARCEL_CHANGED, GRANTS_NEEDED),
            follow_parcel,
            lane=Lane.CODE,
            prepare=delivery,
        ),
        Consumer(
            "access_grants.send_code",
            (CODE_READY,),
            send_code,
            lane=Lane.CODE,
            retry=RetryPolicy(give_up_after=KEEP_SENDING_FOR),
            prepare=delivery,
        ),
        Consumer(
            "access_grants.send_hand_on",
            (HAND_ON_READY,),
            send_bundle,
            lane=Lane.CODE,
            retry=RetryPolicy(give_up_after=KEEP_SENDING_FOR),
            prepare=delivery,
        ),
        Consumer(
            "access_grants.tell_locked",
            (CODE_LOCKED,),
            tell_locked,
            lane=Lane.MESSAGE,
            prepare=delivery,
        ),
    ]
