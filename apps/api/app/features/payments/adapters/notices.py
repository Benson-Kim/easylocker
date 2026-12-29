import logging
from datetime import timedelta
from functools import lru_cache
from uuid import UUID

from app.features.payments.ports import RefundNotice, SellerMoneyNotices
from app.shared.logs import log_event
from app.shared.settings import DatabaseSettings

logger = logging.getLogger(__name__)


class NoMoneyNoticeSender(Exception):
    """A deployment error: sellers would not hear that money went back."""


class LoggedMoneyNotices:
    """For development. The log says that a seller would have been told, and which one."""

    def refunded(self, notice: RefundNotice, *, message_id: UUID, timeout: timedelta) -> None:
        log_event(
            logger,
            logging.INFO,
            "seller_notice.refunded",
            message_id=str(message_id),
            seller_id=str(notice.seller_id),
            refund_id=str(notice.refund_id),
        )


@lru_cache
def money_notices_from_settings() -> SellerMoneyNotices:
    settings = DatabaseSettings()
    if not settings.in_development:
        raise NoMoneyNoticeSender(f"no message provider is set up for {settings.environment}")
    return LoggedMoneyNotices()
