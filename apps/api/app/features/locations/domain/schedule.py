from collections.abc import Iterator
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone
from itertools import pairwise
from zoneinfo import ZoneInfo

from app.shared.errors import Conflict, ValidationFailed

MIDNIGHT = time(0)
MAX_WEEKLY = 28
MAX_EXCEPTIONS = 100
LONGEST_SEARCH_DAYS = 400


@dataclass(frozen=True, order=True)
class Hours:
    """Open from opens until just before closes, on one day. Closing at 00:00 means the end of
    that day. Hours that run past midnight are entered as two days."""

    opens: time
    closes: time

    def __post_init__(self) -> None:
        if self.opens.tzinfo or self.closes.tzinfo:
            raise ValidationFailed("Opening hours are local times.", code="invalid_hours")
        if self.closes != MIDNIGHT and self.closes <= self.opens:
            raise ValidationFailed("A place closes after it opens.", code="invalid_hours")

    def ends_before(self, other: "Hours") -> bool:
        return self.closes != MIDNIGHT and self.closes <= other.opens

    def on(self, day: date, zone: ZoneInfo) -> tuple[datetime, datetime]:
        last_day = day + timedelta(days=1) if self.closes == MIDNIGHT else day
        start = datetime.combine(day, self.opens, zone)
        end = datetime.combine(last_day, self.closes, zone)
        return start.astimezone(timezone.utc), end.astimezone(timezone.utc)


@dataclass(frozen=True)
class WeekdayHours:
    """weekday is 0 for Monday to 6 for Sunday."""

    weekday: int
    hours: Hours

    def __post_init__(self) -> None:
        if not 0 <= self.weekday <= 6:
            raise ValidationFailed("A weekday is 0 (Monday) to 6 (Sunday).", code="invalid_hours")


@dataclass(frozen=True)
class DayException:
    """Replaces the weekly hours of one date. Without hours the place is closed that day."""

    on_date: date
    hours: Hours | None = None


@dataclass(frozen=True)
class Schedule:
    weekly: tuple[WeekdayHours, ...] = ()
    exceptions: tuple[DayException, ...] = ()

    def __post_init__(self) -> None:
        if len(self.weekly) > MAX_WEEKLY or len(self.exceptions) > MAX_EXCEPTIONS:
            raise ValidationFailed("There are too many opening hours.", code="invalid_hours")
        dates = [item.on_date for item in self.exceptions]
        if len(set(dates)) != len(dates):
            raise ValidationFailed("A date has two exceptions.", code="invalid_hours")
        for weekday in range(7):
            if any(not a.ends_before(b) for a, b in pairwise(self.usual_hours_on(weekday))):
                raise ValidationFailed("Two opening hours overlap.", code="overlapping_hours")

    @property
    def ever_opens(self) -> bool:
        return bool(self.weekly)

    def hours_on(self, day: date) -> list[Hours]:
        for item in self.exceptions:
            if item.on_date == day:
                return [item.hours] if item.hours else []
        return self.usual_hours_on(day.weekday())

    def is_open(self, at: datetime, zone: ZoneInfo) -> bool:
        local = at.astimezone(zone)
        spans = (hours.on(local.date(), zone) for hours in self.hours_on(local.date()))
        return any(start <= at < end for start, end in spans)

    def after_open_time(self, start: datetime, open_for: timedelta, zone: ZoneInfo) -> datetime:
        """The moment the place has been open for that long since start."""
        left = open_for
        for opens, closes in self._spans_from(start, zone):
            span = closes - max(opens, start)
            if span >= left:
                return max(opens, start) + left
            left -= max(span, timedelta(0))
        raise Conflict("This location does not open often enough.", code="never_open_long_enough")

    def usual_hours_on(self, weekday: int) -> list[Hours]:
        """Without the exceptions of single dates."""
        return sorted(item.hours for item in self.weekly if item.weekday == weekday)

    def _spans_from(self, start: datetime, zone: ZoneInfo) -> Iterator[tuple[datetime, datetime]]:
        first = start.astimezone(zone).date()
        for offset in range(LONGEST_SEARCH_DAYS):
            day = first + timedelta(days=offset)
            for hours in self.hours_on(day):
                opens, closes = hours.on(day, zone)
                if closes > start:
                    yield opens, closes
