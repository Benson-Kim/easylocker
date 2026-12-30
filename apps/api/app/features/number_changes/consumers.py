from collections.abc import Callable
from typing import Protocol
from uuid import UUID

from app.features.number_changes.events import CHANGE_STARTED, CHANGE_WRITTEN
from app.features.number_changes.queries import seller_to_ask
from app.shared.consumers import Consumer, Lane, Message, PermanentFailure, Work
from app.shared.uow import UnitOfWork


class ChangeNotices(Protocol):
    """Joins a transaction and sends after it."""

    def seller_is_asked(self, parcel_id: UUID, seller_id: UUID, change_id: UUID) -> None: ...

    def number_will_change(self, parcel_id: UUID, change_id: UUID) -> None:
        """To the phone the parcel has until now, and to the seller."""


def number_change_consumers(
    notices: Callable[[UnitOfWork], ChangeNotices],
) -> list[Consumer]:
    def ask_the_seller(message: Message, work: Work) -> None:
        change_id = UUID(message.payload["change_id"])
        with work.unit_of_work() as uow:
            found = seller_to_ask(uow.session, change_id)
            if found is not None:
                notices(uow).seller_is_asked(*found, change_id)

    def tell_both(message: Message, work: Work) -> None:
        if message.subject is None:
            raise PermanentFailure("a change of a number names its parcel")
        with work.unit_of_work() as uow:
            notices(uow).number_will_change(message.subject.id, UUID(message.payload["change_id"]))

    return [
        Consumer(
            "number_changes.ask_the_seller", (CHANGE_WRITTEN,), ask_the_seller, lane=Lane.MESSAGE
        ),
        Consumer("number_changes.tell_both", (CHANGE_STARTED,), tell_both, lane=Lane.CODE),
    ]
