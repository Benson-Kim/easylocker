import logging
import sys
from collections.abc import Sequence
from datetime import timedelta
from typing import TextIO

from app.features.messages.domain.message import Accepted, Answer, Report
from app.features.messages.ports import Sms, UnreadableReport
from app.shared.logs import log_event
from app.shared.secret import Secret

logger = logging.getLogger(__name__)

NAME = "console"


class Console:
    """For development. A message is written only to a terminal someone is looking at. When the
    output goes to a file or a collector it is a log, and the text is left out."""

    name = NAME
    names_attempts_itself = False
    can_be_asked = True

    def __init__(self, terminal: TextIO | None = None) -> None:
        self._terminal = terminal or sys.stdout

    def serves(self, phone: Secret) -> bool:
        return True

    def send(self, sms: Sms, timeout: timedelta) -> Answer:
        shown = self._terminal.isatty()
        if shown:
            self._terminal.write(f"To {sms.to.reveal()}: {sms.text.reveal()}\n")
            self._terminal.flush()
        event = "message.printed" if shown else "message.not_shown"
        log_event(logger, logging.INFO, event, attempt_id=str(sms.reference))
        return Accepted(None)

    def ask(self, reference: str, timeout: timedelta) -> Report | None:
        return Report(reference)

    def read(self, body: bytes, signature: str | None) -> Sequence[Report]:
        raise UnreadableReport
