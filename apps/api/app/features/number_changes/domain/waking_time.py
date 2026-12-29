from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

HOUR = timedelta(hours=1)
LONGEST = timedelta(days=14)


def waking_time_from(
    start: datetime, minutes: int, *, wakes: int, sleeps: int, zone: ZoneInfo
) -> datetime:
    """The moment when this many minutes between the two hours have gone by. A message at night is
    read in the morning, so the night does not count. The same hour twice means there is none."""

    def is_awake(moment: datetime) -> bool:
        hour = moment.astimezone(zone).hour
        if wakes == sleeps:
            return True
        if wakes < sleeps:
            return wakes <= hour < sleeps
        return hour >= wakes or hour < sleeps

    left, now, end = timedelta(minutes=minutes), start.astimezone(timezone.utc), start + LONGEST
    while now < end:
        full_hour = now.astimezone(zone).replace(minute=0, second=0, microsecond=0) + HOUR
        until = full_hour.astimezone(timezone.utc)
        if is_awake(now):
            if now + left <= until:
                return now + left
            left -= until - now
        now = until
    return end
