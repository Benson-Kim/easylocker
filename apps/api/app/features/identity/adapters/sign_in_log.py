import logging
from uuid import UUID

from app.shared.logs import log_event

logger = logging.getLogger(__name__)


class LoggedRefusals:
    def refused(self, method: str, cause: str, user_id: UUID | None = None) -> None:
        log_event(
            logger,
            logging.INFO,
            "sign_in.refused",
            method=method,
            cause=cause,
            user_id=str(user_id) if user_id else None,
        )
