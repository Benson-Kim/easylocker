from collections.abc import Callable
from dataclasses import dataclass

from app.features.access_grants.events import (
    CODE_LOCKED,
    CODE_READY,
    GRANTS_NEEDED,
    HAND_ON_READY,
)
from app.features.access_grants.ports import CodeNotifier
from app.features.access_grants.queries import locked_since
from app.features.access_grants.wiring import AccessGrantTools, issuing
from app.features.parcels.events import PARCEL_CHANGED
from app.shared.consumers import Consumer, Lane, Message, PermanentFailure, Work
from app.shared.uow import UnitOfWork


@dataclass(frozen=True)
class GrantDelivery:
    tools: AccessGrantTools
    notifier: Callable[[UnitOfWork], CodeNotifier]


def access_grant_consumers(delivery: Callable[[], GrantDelivery]) -> list[Consumer]:
    def follow_parcel(message: Message, work: Work) -> None:
        if message.subject is None:
            raise PermanentFailure("a changed parcel is named")
        with work.unit_of_work() as uow:
            issuing(uow, delivery().tools).follow(message.subject.id)

    def send_code(message: Message, work: Work) -> None:
        if message.subject is None:
            raise PermanentFailure("a code to send names its grant")
        with work.unit_of_work() as uow:
            delivery().notifier(uow).code_ready(message.subject.id, event_id=message.id)

    def send_bundle(message: Message, work: Work) -> None:
        if message.subject is None:
            raise PermanentFailure("parcels to hand on are named")
        with work.unit_of_work() as uow:
            delivery().notifier(uow).bundle_ready(message.subject.id, event_id=message.id)

    def tell_locked(message: Message, work: Work) -> None:
        """Nothing is said once another code was made."""
        if message.subject is None:
            raise PermanentFailure("a locked code names its parcel")
        with work.unit_of_work() as uow:
            if locked_since(uow.session, message.subject.id) is not None:
                delivery().notifier(uow).locked(message.subject.id, event_id=message.id)

    return [
        Consumer(
            "access_grants.follow_parcel",
            (PARCEL_CHANGED, GRANTS_NEEDED),
            follow_parcel,
            lane=Lane.CODE,
            prepare=delivery,
        ),
        Consumer("access_grants.send_code", (CODE_READY,), send_code, lane=Lane.CODE),
        Consumer("access_grants.send_bundle", (HAND_ON_READY,), send_bundle, lane=Lane.CODE),
        Consumer("access_grants.tell_locked", (CODE_LOCKED,), tell_locked, lane=Lane.MESSAGE),
    ]
