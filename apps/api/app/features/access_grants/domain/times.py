from datetime import datetime, timedelta, timezone

from app.features.access_grants.domain.errors import InvalidGrantError

_EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)
_MILLISECOND = timedelta(milliseconds=1)


def to_ms(moment: datetime) -> int:
    if moment.utcoffset() is None:
        raise InvalidGrantError("a time has no time zone")
    return (moment - _EPOCH) // _MILLISECOND


def duration_ms(duration: timedelta) -> int:
    if duration < timedelta(0):
        raise InvalidGrantError("a duration is negative")
    return duration // _MILLISECOND
