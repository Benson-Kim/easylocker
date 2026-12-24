from sqlalchemy.dialects.postgresql import insert

from app.shared.consumers import Consumer, Consumers, Lane, Message, PermanentFailure, Work
from devdb.sample.events import NOTE_ARCHIVED, NOTE_REVISED, NOTE_WRITTEN
from devdb.sample.tables import NoteFeedRow


def add_to_feed(message: Message, work: Work) -> None:
    if message.subject is None:
        raise PermanentFailure("a note event names its note")
    with work.unit_of_work() as uow:
        uow.session.execute(
            insert(NoteFeedRow)
            .values(
                message_id=message.id,
                note_id=message.subject.id,
                topic=message.topic,
                version=message.payload["version"],
                created_at=work.clock.now(),
            )
            .on_conflict_do_nothing(index_elements=["message_id"])
        )


SAMPLE_CONSUMERS = Consumers(
    [
        Consumer(
            "note.feed",
            (NOTE_WRITTEN, NOTE_REVISED, NOTE_ARCHIVED),
            add_to_feed,
            lane=Lane.BULK,
            ordered=True,
        )
    ]
)
