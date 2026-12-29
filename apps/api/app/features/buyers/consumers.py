from collections.abc import Callable

from app.features.buyers.events import PHONE_CHECK_ASKED
from app.features.buyers.wiring import BuyerPartners, sending_checks
from app.shared.consumers import Consumer, Lane, Message, PermanentFailure, Work


def buyer_consumers(partners: Callable[[], BuyerPartners]) -> list[Consumer]:
    def send_check(message: Message, work: Work) -> None:
        if message.subject is None:
            raise PermanentFailure("a check to send is named")
        with work.unit_of_work() as uow:
            sending_checks(uow, partners()).send(message.subject.id)

    return [Consumer("buyers.send_phone_check", (PHONE_CHECK_ASKED,), send_check, lane=Lane.CODE)]
