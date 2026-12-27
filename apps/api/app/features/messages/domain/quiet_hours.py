from dataclasses import dataclass
from datetime import datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo


@dataclass(frozen=True)
class QuietHours:
    """From `starts` until `ends`, usually over midnight. The same hour twice means never."""

    starts: int
    ends: int
    zone: ZoneInfo

    def contain(self, moment: datetime) -> bool:
        hour = moment.astimezone(self.zone).hour
        if self.starts <= self.ends:
            return self.starts <= hour < self.ends
        return hour >= self.starts or hour < self.ends

    def next_moment(self, now: datetime) -> datetime:
        """Now, or when the quiet hours end."""
        if not self.contain(now):
            return now
        local = now.astimezone(self.zone)
        day = local.date()
        if local.hour >= self.ends:
            day += timedelta(days=1)
        return datetime.combine(day, time(self.ends), self.zone).astimezone(timezone.utc)
