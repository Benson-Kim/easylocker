from collections.abc import Callable, Sequence
from datetime import timedelta
from uuid import UUID

from app.features.messages.commands.sending import Later
from app.features.messages.events import CODE_DUE, HEARD_LATE, MESSAGE_DUE, REPORT_DUE
from app.features.messages.ports import SmsProvider
from app.features.messages.wiring import (
    MessagePartners,
    deliver,
    give_up,
    look_for_report,
    planning,
)
from app.shared.consumers import Consumer, Lane, Message, PermanentFailure, RetryLater, Work
from app.shared.ports import Topic
from app.shared.retry import RetryPolicy
from app.shared.uow import UnitOfWork

FOR_ONE_MESSAGE = timedelta(seconds=25)
CODES_TRIED_FOR = timedelta(hours=72)
"""No code works longer."""
OTHERS_TRIED_FOR = timedelta(hours=24)


def message_consumers(
    partners: MessagePartners,
    providers: Callable[[], Sequence[SmsProvider]],
    *,
    parcel_changed: Topic,
    heard_late: Callable[[UnitOfWork, UUID], None],
) -> list[Consumer]:
    """`parcel_changed` is the topic that says so: this feature does not know parcels."""

    def send(message: Message, work: Work) -> RetryLater | None:
        step = deliver(work, partners, providers(), _subject(message))
        return RetryLater(step.after) if isinstance(step, Later) else None

    def nobody_took_it(message: Message, uow: UnitOfWork) -> None:
        give_up(uow, _subject(message))

    def report_due(message: Message, work: Work) -> None:
        attempt_id = UUID(message.payload["attempt_id"])
        look_for_report(work, providers(), _subject(message), attempt_id)

    def follow(message: Message, work: Work) -> None:
        with work.unit_of_work() as uow:
            planning(uow, partners).follow(_subject(message))

    def leave_time(message: Message, work: Work) -> None:
        with work.unit_of_work() as uow:
            heard_late(uow, _subject(message))

    return [
        Consumer(
            "messages.send_code",
            (CODE_DUE,),
            send,
            lane=Lane.CODE,
            retry=RetryPolicy(give_up_after=CODES_TRIED_FOR),
            timeout=FOR_ONE_MESSAGE,
            on_dead=nobody_took_it,
            prepare=providers,
        ),
        Consumer(
            "messages.send",
            (MESSAGE_DUE,),
            send,
            lane=Lane.MESSAGE,
            retry=RetryPolicy(give_up_after=OTHERS_TRIED_FOR),
            timeout=FOR_ONE_MESSAGE,
            on_dead=nobody_took_it,
            prepare=providers,
        ),
        Consumer(
            "messages.report_due",
            (REPORT_DUE,),
            report_due,
            lane=Lane.CODE,
            timeout=FOR_ONE_MESSAGE,
            max_threads=1,
        ),
        Consumer("messages.follow_parcel", (parcel_changed,), follow),
        Consumer("messages.heard_late", (HEARD_LATE,), leave_time),
    ]


def _subject(message: Message) -> UUID:
    if message.subject is None:
        raise PermanentFailure("the message names nothing")
    return message.subject.id
