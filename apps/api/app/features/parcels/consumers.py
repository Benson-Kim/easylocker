from collections.abc import Callable
from uuid import UUID

from app.features.capacity.events import RESERVATION_EXPIRED
from app.features.parcels.events import PARCEL_CANCELLED
from app.features.parcels.ports import SellerNotices
from app.features.parcels.wiring import ParcelPartners, lost_place, was_taken_in_after_all
from app.shared.consumers import Consumer, Lane, Message, PermanentFailure, Work
from app.shared.uow import UnitOfWork


def parcel_consumers(
    partners: ParcelPartners, notices: Callable[[UnitOfWork], SellerNotices]
) -> list[Consumer]:
    def release_space(message: Message, work: Work) -> None:
        """Not when somebody had taken the parcel in by then: that place counts it until it goes
        home."""
        parcel_id = _parcel_of(message)
        with work.unit_of_work() as uow:
            if not was_taken_in_after_all(uow, parcel_id):
                partners.capacity(uow).release(str(parcel_id))

    def tell_place_lost(message: Message, work: Work) -> None:
        """Nothing is said when the parcel has arrived or ended, or has its place back by now."""
        with work.unit_of_work() as uow:
            lost = lost_place(uow, partners, _parcel_of(message))
            if lost is not None:
                notices(uow).place_lost(lost, event_id=message.id)

    return [
        Consumer("parcels.release_space", (PARCEL_CANCELLED,), release_space),
        Consumer(
            "parcels.tell_place_lost",
            (RESERVATION_EXPIRED,),
            tell_place_lost,
            lane=Lane.MESSAGE,
        ),
    ]


def _parcel_of(message: Message) -> UUID:
    if message.subject is None:
        raise PermanentFailure("the message names no parcel")
    return message.subject.id
