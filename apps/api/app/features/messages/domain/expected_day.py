"""When a parcel is expected. A day is shown and never promised."""

from collections.abc import Collection
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

SUNDAY = 6
LONGEST_BREAK = 60


@dataclass(frozen=True)
class WorkingDays:
    """Monday to Saturday, without closed days. `closed` holds days as `12-25`, for every year, or
    as `2027-03-26`."""

    zone: ZoneInfo
    closed: Collection[str]

    def is_one(self, day: date) -> bool:
        iso = day.isoformat()
        return day.weekday() != SUNDAY and iso not in self.closed and iso[5:] not in self.closed

    def after(self, day: date, count: int = 1) -> date:
        for _ in range(count):
            day += timedelta(days=1)
            for _ in range(LONGEST_BREAK):
                if self.is_one(day):
                    break
                day += timedelta(days=1)
        return day

    def today(self, now: datetime) -> date:
        return now.astimezone(self.zone).date()


@dataclass(frozen=True)
class Pace:
    """What is left with a seller by `cut_off` is expected `days` working days later. From
    `late_from` on that day it is late when it is not there, and from `last_hour` on also when a
    rider is out with it."""

    days: int
    cut_off: int
    late_from: int
    last_hour: int

    def expected(self, left_at: datetime, calendar: WorkingDays) -> date:
        local = left_at.astimezone(calendar.zone)
        start = local.date()
        if local.hour >= self.cut_off or not calendar.is_one(start):
            start = calendar.after(start)
        return calendar.after(start, self.days)

    def is_late(self, day: date, now: datetime, calendar: WorkingDays, *, is_out: bool) -> bool:
        """`day` is the last one that somebody was told."""
        today = calendar.today(now)
        if not calendar.is_one(today):
            return False
        return today > day or (today == day and self._is_over(now, calendar, is_out=is_out))

    def new_day(self, now: datetime, calendar: WorkingDays, *, is_out: bool) -> date:
        """The next day it can still come on."""
        today = calendar.today(now)
        if calendar.is_one(today) and not self._is_over(now, calendar, is_out=is_out):
            return today
        return calendar.after(today)

    def _is_over(self, now: datetime, calendar: WorkingDays, *, is_out: bool) -> bool:
        return now.astimezone(calendar.zone).hour >= (self.last_hour if is_out else self.late_from)
