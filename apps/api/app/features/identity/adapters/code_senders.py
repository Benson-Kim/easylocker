import logging
import sys
from datetime import timedelta
from typing import TextIO
from uuid import UUID

from app.features.identity.ports import SignInCode
from app.shared.logs import log_event

logger = logging.getLogger(__name__)


class ConsoleCodeSender:
    """For development. The code is written only to a terminal someone is looking at. When the
    output goes to a file or a collector it is a log, and the code is left out."""

    def __init__(self, terminal: TextIO | None = None) -> None:
        self._terminal = terminal or sys.stdout

    def send(self, message: SignInCode, *, message_id: UUID, timeout: timedelta) -> None:
        shown = self._terminal.isatty()
        if shown:
            minutes = int(message.valid_for.total_seconds() // 60)
            self._terminal.write(
                f"To {message.phone.reveal()}: your sign-in code is {message.code.reveal()}."
                f" It works for {minutes} minutes.\n"
            )
            self._terminal.flush()
        log_event(
            logger,
            logging.INFO,
            "sign_in_message.printed" if shown else "sign_in_message.not_shown",
            message_id=str(message_id),
        )
