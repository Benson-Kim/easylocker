from collections.abc import Callable
from functools import lru_cache
from uuid import UUID

from app.features.capacity.events import RESERVATION_EXPIRED
from app.features.holds.events import HOLD_CHANGED
from app.features.locations.events import BACK_IN_SERVICE, OUT_OF_SERVICE
from app.features.parcels.adapters import LoggedNotices
from app.features.parcels.events import (
    PARCEL_CANCELLED,
    PARCEL_DISPUTED,
    PARCEL_REFUSED,
    PARCEL_SEALED,
    PLACE_NEWS,
)
from app.features.parcels.ports import ParcelNotices, RecipientNotices, SellerNotices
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
from app.shared.settings import DatabaseSettings


class NoNoticeSender(Exception):
    """A deployment error: sellers would not hear that a place was given up."""


@lru_cache
def notices_from_settings() -> ParcelNotices:
    settings = DatabaseSettings()
    if not settings.in_development:
        raise NoNoticeSender(f"no message provider is set up for {settings.environment}")
    return LoggedNotices()


def parcel_consumers(
    partners: ParcelPartners, notices: Callable[[], SellerNotices] = notices_from_settings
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
        sender = notices()
        with work.unit_of_work() as uow:
            lost = lost_place(uow, partners, _parcel_of(message))
        if lost is not None:
            sender.place_lost(lost, message_id=message.id, timeout=work.time_left())

    return [
        Consumer("parcels.release_space", (PARCEL_CANCELLED,), release_space),
        Consumer(
            "parcels.tell_place_lost",
            (RESERVATION_EXPIRED,),
            tell_place_lost,
            lane=Lane.MESSAGE,
            prepare=notices,
        ),
    ]


def recipient_consumers(
    partners: ParcelPartners, notices: Callable[[], RecipientNotices] = notices_from_settings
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
        sender, is_back = notices(), bool(message.payload["is_back"])
        with work.unit_of_work() as uow:
            news = place_news(uow, partners, _parcel_of(message), is_back=is_back)
        if news is not None:
            sender.place_news(news, message_id=message.id, timeout=work.time_left())

    def tell_of_refusal(message: Message, work: Work) -> None:
        sender = notices()
        with work.unit_of_work() as uow:
            notice = refused_parcel(uow, _parcel_of(message))
        if notice is not None:
            sender.refused(notice, message_id=message.id, timeout=work.time_left())

    def tell_of_seal(message: Message, work: Work) -> None:
        sender = notices()
        with work.unit_of_work() as uow:
            notice = sealed_parcel(uow, _parcel_of(message))
        if notice is not None:
            sender.sealed(notice, message_id=message.id, timeout=work.time_left())

    def tell_of_put_back(message: Message, work: Work) -> None:
        sender = notices()
        with work.unit_of_work() as uow:
            notice = put_back_parcel(uow, _parcel_of(message))
        if notice is not None:
            sender.put_back(notice, message_id=message.id, timeout=work.time_left())

    def telling(name: str, topic: Topic, tell: Callable[[Message, Work], None]) -> Consumer:
        return Consumer(name, (topic,), tell, lane=Lane.MESSAGE, prepare=notices)

    return [
        telling("parcels.tell_refused", PARCEL_REFUSED, tell_of_refusal),
        telling("parcels.tell_put_back", PARCEL_DISPUTED, tell_of_put_back),
        telling("parcels.tell_sealed", PARCEL_SEALED, tell_of_seal),
        Consumer("parcels.place_out_of_service", (OUT_OF_SERVICE,), outage_began),
        Consumer("parcels.give_time_back", (BACK_IN_SERVICE,), outage_ended),
        Consumer("parcels.hold_changed", (HOLD_CHANGED,), hold_changed),
        telling("parcels.tell_place_news", PLACE_NEWS, tell_recipient),
    ]


def _place_of(message: Message) -> UUID:
    if message.subject is None:
        raise PermanentFailure("the message names no location")
    return message.subject.id


def _parcel_of(message: Message) -> UUID:
    if message.subject is None:
        raise PermanentFailure("the message names no parcel")
    return message.subject.id
