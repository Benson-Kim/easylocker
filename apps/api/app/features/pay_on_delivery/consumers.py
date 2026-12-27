from collections.abc import Callable
from datetime import timedelta
from functools import lru_cache
from uuid import UUID

from app.features.pay_on_delivery.adapters import LoggedPaymentNotices
from app.features.pay_on_delivery.domain.record import Channel
from app.features.pay_on_delivery.events import (
    RECIPIENT_MUST_CHOOSE,
    SELLER_ANSWERED,
    SELLER_ASKED,
    SELLER_REMINDER_DUE,
    SELLER_SAID_REPAID,
    SETTLEMENT_OPENED,
    WAIT_ENDED,
)
from app.features.pay_on_delivery.ports import PaymentNotices, PeopleWhoAnswer
from app.features.pay_on_delivery.wiring import (
    asking,
    claim_now,
    money_to_settle,
    recipient_update,
    seller_question,
    seller_reminder,
)
from app.shared.consumers import Consumer, Lane, Message, PermanentFailure, Work
from app.shared.retry import RetryPolicy
from app.shared.settings import DatabaseSettings
from app.shared.uow import UnitOfWork

KEEP_ASKING_FOR = timedelta(hours=1)
"""After that the reminders and support have taken over."""


class NoPaymentNotices(Exception):
    """A deployment error: nobody would hear that a payment waits for an answer."""


@lru_cache
def notices_from_settings() -> PaymentNotices:
    settings = DatabaseSettings()
    if not settings.in_development:
        raise NoPaymentNotices(f"no message provider is set up for {settings.environment}")
    return LoggedPaymentNotices()


def pay_on_delivery_consumers(
    people: Callable[[UnitOfWork], PeopleWhoAnswer],
    notices: Callable[[], PaymentNotices] = notices_from_settings,
) -> list[Consumer]:
    """Each reads the payment as it is by then, and says nothing that is no longer true."""

    def reached(
        work: Work, parcel_id: UUID, claim: int, send: Callable[[], Channel | None]
    ) -> None:
        """Whether it got out is written down before the message is tried again."""
        try:
            channel = send()
        except Exception:
            with work.unit_of_work() as uow:
                asking(uow).not_reached(parcel_id, claim)
            raise
        if channel is not None:
            with work.unit_of_work() as uow:
                asking(uow).told(parcel_id, claim, channel)

    def ask_seller(message: Message, work: Work) -> None:
        sender, parcel_id = notices(), _parcel_of(message)
        claim, person_id = message.payload["claim"], UUID(message.payload["person_id"])
        with work.unit_of_work() as uow:
            notice = seller_question(uow, people(uow), parcel_id, person_id, claim)
        if notice is None:
            return
        reached(
            work,
            parcel_id,
            claim,
            lambda: sender.ask_seller(notice, message_id=message.id, timeout=work.time_left()),
        )

    def remind_seller(message: Message, work: Work) -> None:
        sender, parcel_id = notices(), _parcel_of(message)
        with work.unit_of_work() as uow:
            notice, claim = seller_reminder(uow, parcel_id), claim_now(uow, parcel_id)
        if notice is None:
            return
        reached(
            work,
            parcel_id,
            claim,
            lambda: sender.remind_seller(notice, message_id=message.id, timeout=work.time_left()),
        )

    def update_recipient(message: Message, work: Work) -> None:
        sender, parcel_id = notices(), _parcel_of(message)
        answered = message.topic == SELLER_ANSWERED.name
        with work.unit_of_work() as uow:
            notice = recipient_update(uow, parcel_id, answered=answered)
        if notice is not None:
            sender.update_recipient(notice, message_id=message.id, timeout=work.time_left())

    def tell_seller_to_settle(message: Message, work: Work) -> None:
        sender, parcel_id = notices(), _parcel_of(message)
        with work.unit_of_work() as uow:
            notice = money_to_settle(uow, parcel_id)
        if notice is not None:
            sender.tell_seller_to_settle(notice, message_id=message.id, timeout=work.time_left())

    def tell_recipient_of_settlement(message: Message, work: Work) -> None:
        sender, parcel_id = notices(), _parcel_of(message)
        with work.unit_of_work() as uow:
            notice = money_to_settle(uow, parcel_id)
        if notice is not None:
            sender.tell_recipient_of_settlement(
                notice, message_id=message.id, timeout=work.time_left()
            )

    return [
        Consumer(
            "pay_on_delivery.ask_seller",
            (SELLER_ASKED,),
            ask_seller,
            lane=Lane.MESSAGE,
            retry=RetryPolicy(give_up_after=KEEP_ASKING_FOR),
            prepare=notices,
        ),
        Consumer(
            "pay_on_delivery.remind_seller",
            (SELLER_REMINDER_DUE,),
            remind_seller,
            lane=Lane.MESSAGE,
            prepare=notices,
        ),
        Consumer(
            "pay_on_delivery.update_recipient",
            (RECIPIENT_MUST_CHOOSE, WAIT_ENDED, SELLER_ANSWERED),
            update_recipient,
            lane=Lane.MESSAGE,
            prepare=notices,
        ),
        Consumer(
            "pay_on_delivery.tell_seller_to_settle",
            (SETTLEMENT_OPENED,),
            tell_seller_to_settle,
            lane=Lane.MESSAGE,
            prepare=notices,
        ),
        Consumer(
            "pay_on_delivery.tell_recipient_of_settlement",
            (SETTLEMENT_OPENED, SELLER_SAID_REPAID),
            tell_recipient_of_settlement,
            lane=Lane.MESSAGE,
            prepare=notices,
        ),
    ]


def _parcel_of(message: Message) -> UUID:
    if message.subject is None:
        raise PermanentFailure("the message names no parcel")
    return message.subject.id
