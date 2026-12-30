from collections.abc import Callable
from uuid import UUID

from app.features.capacity.events import RESERVATION_EXPIRED
from app.features.holds.events import HOLD_CHANGED
from app.features.locations.events import BACK_IN_SERVICE, OUT_OF_SERVICE
from app.features.parcels.events import (
    MORE_TIME_GIVEN,
    PARCEL_CANCELLED,
    PARCEL_DISPUTED,
    PARCEL_REFUSED,
    PARCEL_SEALED,
    PLACE_NEWS,
)
from app.features.parcels.ports import RecipientNotices, SellerNotices
from app.features.parcels.wiring import (
    ParcelPartners,
    lost_place,
    place_news,
    place_outages,
    put_back_parcel,
    refused_parcel,
    sealed_parcel,
    tell_of_hold,
    was_taken_in_after_all,
)
from app.shared.consumers import Consumer, Lane, Message, PermanentFailure, Work
from app.shared.ports import Topic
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


def recipient_consumers(
    partners: ParcelPartners, notices: Callable[[UnitOfWork], RecipientNotices]
) -> list[Consumer]:
    def outage_began(message: Message, work: Work) -> None:
        with work.unit_of_work() as uow:
            place_outages(uow, partners).began(_place_of(message))

    def outage_ended(message: Message, work: Work) -> None:
        outage_id = UUID(message.payload["outage_id"])
        with work.unit_of_work() as uow:
            place_outages(uow, partners).ended(_place_of(message), outage_id)

    def hold_changed(message: Message, work: Work) -> None:
        """Some at a time, so that a big seller does not keep one transaction open."""
        if message.subject is None:
            raise PermanentFailure("the message names no hold")
        more = True
        while more:
            with work.unit_of_work() as uow:
                more = tell_of_hold(uow, message.subject.id)

    def tell_recipient(message: Message, work: Work) -> None:
        """Nothing is said that is no longer true."""
        is_back = bool(message.payload["is_back"])
        with work.unit_of_work() as uow:
            news = place_news(uow, partners, _parcel_of(message), is_back=is_back)
            if news is not None:
                notices(uow).place_news(news, event_id=message.id)

    def tell_of_refusal(message: Message, work: Work) -> None:
        with work.unit_of_work() as uow:
            notice = refused_parcel(uow, _parcel_of(message))
            if notice is not None:
                notices(uow).refused(notice, event_id=message.id)

    def tell_of_seal(message: Message, work: Work) -> None:
        with work.unit_of_work() as uow:
            notice = sealed_parcel(uow, _parcel_of(message))
            if notice is not None:
                notices(uow).sealed(notice, event_id=message.id)

    def tell_of_put_back(message: Message, work: Work) -> None:
        with work.unit_of_work() as uow:
            notice = put_back_parcel(uow, _parcel_of(message))
            if notice is not None:
                notices(uow).put_back(notice, event_id=message.id)

    def tell_of_more_time(message: Message, work: Work) -> None:
        with work.unit_of_work() as uow:
            notices(uow).more_time(_parcel_of(message), event_id=message.id)

    def telling(name: str, topic: Topic, tell: Callable[[Message, Work], None]) -> Consumer:
        return Consumer(name, (topic,), tell, lane=Lane.MESSAGE)

    return [
        telling("parcels.tell_refused", PARCEL_REFUSED, tell_of_refusal),
        telling("parcels.tell_put_back", PARCEL_DISPUTED, tell_of_put_back),
        telling("parcels.tell_sealed", PARCEL_SEALED, tell_of_seal),
        Consumer("parcels.place_out_of_service", (OUT_OF_SERVICE,), outage_began),
        Consumer("parcels.give_time_back", (BACK_IN_SERVICE,), outage_ended),
        Consumer("parcels.hold_changed", (HOLD_CHANGED,), hold_changed),
        telling("parcels.tell_place_news", PLACE_NEWS, tell_recipient),
        telling("parcels.tell_more_time", MORE_TIME_GIVEN, tell_of_more_time),
    ]


def _place_of(message: Message) -> UUID:
    if message.subject is None:
        raise PermanentFailure("the message names no location")
    return message.subject.id


def _parcel_of(message: Message) -> UUID:
    if message.subject is None:
        raise PermanentFailure("the message names no parcel")
    return message.subject.id
