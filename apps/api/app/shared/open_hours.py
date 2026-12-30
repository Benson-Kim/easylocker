from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

HOUR = timedelta(hours=1)
LONGEST = timedelta(days=14)


def open_time_from(
    start: datetime, minutes: int, *, opens: int, closes: int, zone: ZoneInfo
) -> datetime:
    """When this many minutes between the two hours have gone by, for time that only counts
    while somebody reads or answers. The same hour twice means that it always counts."""

    def is_open(moment: datetime) -> bool:
        hour = moment.astimezone(zone).hour
        if opens == closes:
            return True
        if opens < closes:
            return opens <= hour < closes
        return hour >= opens or hour < closes

    left, now, end = timedelta(minutes=minutes), start.astimezone(timezone.utc), start + LONGEST
    while now < end:
        full_hour = now.astimezone(zone).replace(minute=0, second=0, microsecond=0) + HOUR
        until = full_hour.astimezone(timezone.utc)
        if is_open(now):
            if now + left <= until:
                return now + left
            left -= until - now
        now = until
    return end
