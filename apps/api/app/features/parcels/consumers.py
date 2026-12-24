from collections.abc import Callable

from app.features.parcels.events import PARCEL_CANCELLED
from app.features.parcels.wiring import ParcelPartners
from app.shared.consumers import Consumer, Message, PermanentFailure, Work


def parcel_consumers(partners: Callable[[], ParcelPartners]) -> list[Consumer]:
    """`partners` is asked at delivery, because consumers are declared before settings are read."""

    def release_space(message: Message, work: Work) -> None:
        if message.subject is None:
            raise PermanentFailure("a cancellation names its parcel")
        with work.unit_of_work() as uow:
            partners().capacity(uow.session).release(str(message.subject.id))

    return [Consumer("parcels.release_space", (PARCEL_CANCELLED,), release_space)]
