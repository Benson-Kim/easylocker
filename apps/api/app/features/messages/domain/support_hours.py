from dataclasses import dataclass
from datetime import datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo


@dataclass(frozen=True)
class SupportHours:
    """When somebody answers our phone, every day alike, as `/recipient/contact` tells people. A
    day that would end before it starts has no end."""

    opens: int
    closes: int
    zone: ZoneInfo

    def after(self, start: datetime, answered_for: timedelta) -> datetime:
        """The moment by which somebody has answered for so long since `start`. It is never one at
        which nobody does: what would end as we close ends the next morning."""
        if self.closes <= self.opens:
            return start + answered_for
        moment, left = self._open_from(start), answered_for
        while (rest := self._closing(moment) - moment) <= left:
            left -= rest
            moment = self._open_from(self._closing(moment))
        return moment + left

    def _open_from(self, moment: datetime) -> datetime:
        local = moment.astimezone(self.zone)
        if self.opens <= local.hour < self.closes:
            return moment
        day = local.date() + timedelta(days=local.hour >= self.closes)
        return datetime.combine(day, time(self.opens), self.zone).astimezone(timezone.utc)

    def _closing(self, moment: datetime) -> datetime:
        day = moment.astimezone(self.zone).date()
        midnight = datetime.combine(day, time(0), self.zone)
        return (midnight + timedelta(hours=self.closes)).astimezone(timezone.utc)
