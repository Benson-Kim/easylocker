from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import pytest

from app.features.messages.domain.support_hours import SupportHours

NAIROBI = ZoneInfo("Africa/Nairobi")
HOURS = SupportHours(8, 20, NAIROBI)
HOUR = timedelta(hours=1)


def at(text: str) -> datetime:
    return datetime.fromisoformat(text).replace(tzinfo=NAIROBI)


@pytest.mark.parametrize(
    ("start", "until"),
    [
        ("2027-01-29 14:05", "2027-01-29 15:05"),
        ("2027-01-29 18:59", "2027-01-29 19:59"),
        ("2027-01-29 19:00", "2027-01-30 08:00"),
        ("2027-01-29 19:40", "2027-01-30 08:40"),
        ("2027-01-29 20:00", "2027-01-30 09:00"),
        ("2027-01-29 23:00", "2027-01-30 09:00"),
        ("2027-01-30 00:30", "2027-01-30 09:00"),
        ("2027-01-31 19:59", "2027-02-01 08:59"),
    ],
)
def test_only_answered_time_counts(start, until) -> None:
    assert HOURS.after(at(start), HOUR) == at(until)


def test_every_minute_of_a_week_ends_while_somebody_answers() -> None:
    start = datetime(2027, 1, 25, tzinfo=timezone.utc)
    for minutes in range(0, 7 * 24 * 60, 7):
        until = HOURS.after(start + timedelta(minutes=minutes), HOUR).astimezone(NAIROBI)
        assert 8 <= until.hour < 20


def test_a_long_wait_goes_over_several_days() -> None:
    assert HOURS.after(at("2027-01-29 19:00"), 25 * HOUR) == at("2027-01-31 20:00") + 12 * HOUR


@pytest.mark.parametrize("hours", [(0, 24), (20, 8), (9, 9)])
def test_hours_without_an_end_count_every_hour(hours) -> None:
    start = at("2027-01-29 23:30")
    assert SupportHours(*hours, NAIROBI).after(start, HOUR) == start + HOUR
