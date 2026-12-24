from dataclasses import replace
from datetime import date, datetime, time, timedelta, timezone
from itertools import product
from uuid import uuid4
from zoneinfo import ZoneInfo

import pytest

from app.features.locations.domain.location import Location
from app.features.locations.domain.schedule import DayException, Hours, Schedule, WeekdayHours
from app.features.locations.domain.values import (
    LocationDetails,
    LocationKind,
    LocationStatus,
    Position,
)
from app.shared.errors import Conflict
from easylocker_rules import ParcelSize

NOW = datetime(2030, 1, 15, 9, 0, tzinfo=timezone.utc)
NAIROBI = ZoneInfo("Africa/Nairobi")
S = LocationStatus

STEPS = {
    "activate": lambda place: place.activate((), NOW),
    "lose_contact": lambda place: place.lose_contact(NOW),
    "regain_contact": lambda place: place.regain_contact(NOW),
    "report_fault": lambda place: place.report_fault(NOW),
    "clear_fault": lambda place: place.clear_fault(NOW),
    "drain": lambda place: place.drain(NOW),
    "close_when_empty": lambda place: place.close_when_empty(0, NOW),
    "suspend": lambda place: place.suspend(NOW),
}
ALLOWED = {
    ("activate", S.PLANNED): S.ACTIVE,
    ("activate", S.INACTIVE): S.ACTIVE,
    ("activate", S.SUSPENDED): S.ACTIVE,
    ("lose_contact", S.ACTIVE): S.OFFLINE,
    ("regain_contact", S.OFFLINE): S.ACTIVE,
    ("report_fault", S.ACTIVE): S.FAULT,
    ("report_fault", S.OFFLINE): S.FAULT,
    ("clear_fault", S.FAULT): S.ACTIVE,
    ("drain", S.ACTIVE): S.DRAINING,
    ("drain", S.OFFLINE): S.DRAINING,
    ("close_when_empty", S.DRAINING): S.INACTIVE,
    ("suspend", S.ACTIVE): S.SUSPENDED,
}


def location(status: LocationStatus = S.PLANNED) -> Location:
    details = LocationDetails(
        name="Shop",
        address="Street",
        area="CBD",
        position=Position(-1.28, 36.81),
        timezone="Africa/Nairobi",
        max_parcel=ParcelSize(400, 300, 200, 10_000),
    )
    return replace(
        Location.register(uuid4(), LocationKind.POINT, "A1", details, NOW), status=status
    )


@pytest.mark.parametrize(("step", "status"), list(product(STEPS, S)))
def test_every_step_from_every_status(step: str, status: LocationStatus) -> None:
    place = location(status)
    expected = ALLOWED.get((step, status))

    if expected is None:
        with pytest.raises(Conflict):
            STEPS[step](place)
        assert (place.status, place.version) == (status, 1)
    else:
        STEPS[step](place)
        assert (place.status, place.version) == (expected, 2)


def test_only_an_active_location_takes_new_parcels() -> None:
    assert [status for status in S if location(status).accepts_new_parcels] == [S.ACTIVE]


def test_a_location_with_parcels_inside_does_not_close() -> None:
    place = location(S.DRAINING)

    with pytest.raises(Conflict):
        place.close_when_empty(1, NOW)
    assert place.status is S.DRAINING


def nine_to_five(*weekdays: int) -> tuple[WeekdayHours, ...]:
    return tuple(WeekdayHours(day, Hours(time(9), time(17))) for day in weekdays)


def test_closed_days_do_not_count_towards_the_pickup_deadline() -> None:
    schedule = Schedule(nine_to_five(0, 1, 2, 3, 4), (DayException(date(2030, 1, 16)),))
    tuesday_noon = datetime(2030, 1, 15, 12, tzinfo=NAIROBI)

    ends = schedule.after_open_time(tuesday_noon, timedelta(hours=8), NAIROBI)

    assert ends.astimezone(NAIROBI) == datetime(2030, 1, 17, 12, tzinfo=NAIROBI)


def test_a_place_that_never_opens_gives_no_deadline() -> None:
    with pytest.raises(Conflict):
        Schedule().after_open_time(NOW, timedelta(hours=1), NAIROBI)


def test_hours_until_midnight_end_with_the_day() -> None:
    schedule = Schedule((WeekdayHours(1, Hours(time(9), time(0))),))

    assert schedule.is_open(datetime(2030, 1, 15, 23, 59, tzinfo=NAIROBI), NAIROBI)
    assert not schedule.is_open(datetime(2030, 1, 16, 0, 0, tzinfo=NAIROBI), NAIROBI)
