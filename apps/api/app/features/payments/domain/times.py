from datetime import datetime, timedelta

from app.features.payments.domain.errors import InvalidPaymentError


def require_aware(moment: datetime) -> None:
    if moment.utcoffset() is None:
        raise InvalidPaymentError("a time has no time zone")


def has_passed(since: datetime, wait: timedelta, now: datetime) -> bool:
    require_aware(now)
    if wait <= timedelta(0):
        raise InvalidPaymentError("a wait must be longer than zero")
    return now >= since + wait
