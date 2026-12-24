import logging
from collections.abc import Mapping
from datetime import timedelta

from app.shared.logs import log_event
from worker.delivery import Handler, Message

logger = logging.getLogger("worker.note")


def announce_note(message: Message, timeout: timedelta) -> None:
    log_event(logger, logging.INFO, "note.announced", note_id=message.payload["note_id"])


HANDLERS: Mapping[str, Handler] = {
    "note.written": announce_note,
    "note.revised": announce_note,
    "note.archived": announce_note,
}
