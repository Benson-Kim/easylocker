from collections.abc import Callable

from app.features.custody.wiring import CustodyPartners, alerts
from app.features.devices.events import DEVICE_KEY_LOST
from app.shared.consumers import Consumer, Message, PermanentFailure, Work


def custody_consumers(partners: Callable[[], CustodyPartners]) -> list[Consumer]:
    """`partners` is asked at delivery, because consumers are declared before settings are read."""

    def retire_grants(message: Message, work: Work) -> None:
        if message.subject is None:
            raise PermanentFailure("a lost key names its device")
        payload = message.payload
        with work.unit_of_work() as uow:
            alerts(uow, partners()).key_lost(
                message.subject.id,
                lost=payload["events_lost"],
                first=payload["first_lost"],
                last=payload["last_lost"],
            )

    return [Consumer("custody.key_lost", (DEVICE_KEY_LOST,), retire_grants)]
