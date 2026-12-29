from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from app.features.number_changes.domain.waking_time import waking_time_from

NAIROBI = ZoneInfo("Africa/Nairobi")


def at(text: str) -> datetime:
    return datetime.fromisoformat(f"2026-12-{text}").replace(tzinfo=NAIROBI)


@pytest.mark.parametrize(
    ("start", "minutes", "ends"),
    [
        ("29T10:20", 120, "29T12:20"),
        ("29T20:30", 120, "30T08:30"),
        ("29T23:10", 120, "30T09:00"),
        ("29T03:00", 15, "29T07:15"),
        ("29T19:00", 120, "29T21:00"),
        ("29T10:00", 24 * 60, "30T20:00"),
    ],
)
def test_only_the_hours_when_people_read_count(start: str, minutes: int, ends: str) -> None:
    found = waking_time_from(at(start), minutes, wakes=7, sleeps=21, zone=NAIROBI)
    assert found == at(ends)


def test_without_quiet_hours_every_minute_counts() -> None:
    found = waking_time_from(at("29T23:30"), 60, wakes=0, sleeps=0, zone=NAIROBI)
    assert found == at("30T00:30")
