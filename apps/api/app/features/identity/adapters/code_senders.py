import logging
import sys
from datetime import timedelta
from typing import TextIO
from uuid import UUID

from app.features.identity.domain.notices import Notice
from app.features.identity.ports import SignInCode
from app.shared.logs import log_event
from app.shared.secret import Secret

logger = logging.getLogger(__name__)


class ConsoleCodeSender:
    """For development. The code is written only to a terminal someone is looking at. When the
    output goes to a file or a collector it is a log, and the code is left out."""

    def __init__(self, terminal: TextIO | None = None) -> None:
        self._terminal = terminal or sys.stdout

    def send(self, message: SignInCode, *, message_id: UUID, timeout: timedelta) -> None:
        minutes = int(message.valid_for.total_seconds() // 60)
        self._print(
            message.phone,
            f"your sign-in code is {message.code.reveal()}. It works for {minutes} minutes.",
            message_id,
        )

    def send_notice(
        self, phone: Secret, notice: Notice, *, message_id: UUID, timeout: timedelta
    ) -> None:
        self._print(phone, notice.text, message_id)

    def _print(self, phone: Secret, text: str, message_id: UUID) -> None:
        shown = self._terminal.isatty()
        if shown:
            self._terminal.write(f"To {phone.reveal()}: {text}\n")
            self._terminal.flush()
        log_event(
            logger,
            logging.INFO,
            "sign_in_message.printed" if shown else "sign_in_message.not_shown",
            message_id=str(message_id),
        )
