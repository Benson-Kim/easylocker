from collections.abc import Callable, Sequence
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.shared.consumers import Consumer, Message, Work
from app.shared.outbox import OutboxRow
from app.shared.ports import Topic
from app.shared.retry import RetryPolicy

TOPIC = Topic("parcel.sample")
STEADY = RetryPolicy(jitter=lambda: 1.0)


class Recorder:
    def __init__(self, *failures: Exception) -> None:
        self.messages: list[Message] = []
        self._failures = list(failures)

    def __call__(self, message: Message, work: Work) -> None:
        self.messages.append(message)
        if self._failures:
            raise self._failures.pop(0)


def consumer(handle: Callable[[Message, Work], None], **options: Any) -> Consumer:
    options.setdefault("retry", STEADY)
    return Consumer(
        options.pop("name", "sample"), options.pop("topics", (TOPIC,)), handle, **options
    )


def every(sessions: sessionmaker[Session]) -> Sequence[OutboxRow]:
    with sessions() as session:
        return session.scalars(select(OutboxRow).order_by(OutboxRow.position)).all()
