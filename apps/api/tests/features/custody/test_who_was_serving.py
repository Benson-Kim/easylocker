"""A shop's phone says who stands at the counter. It is read beside what the phone recorded."""

from uuid import UUID, uuid4

import pytest

from device_sim.payloads import OnDuty

SETTLED = [("APPLIED", None)]


def duty(unit, crew, person, checked_by=None):
    said = OnDuty(person_id=str(person) if person else None, checked_by=checked_by)
    return crew.outcomes(crew.send(unit, unit.device.record("ON_DUTY", said)))


def refused_by(crew, desk):
    """Something the shop recorded that a person has to look at, as support reads it."""
    phone = crew.phone()
    parcel = crew.parcel(desk.holder)
    crew.send(desk, crew.move(desk, parcel, desk, phone, grant_id=str(uuid4())))
    return parcel


def read(crew, parcel):
    support = crew.world.caller("support")
    [found] = [one for one in crew.exceptions() if str(one["parcel_id"]) == parcel]
    return support.get(f"/custody-exceptions/{found['id']}").json()["events"][0]


def test_support_reads_who_was_serving_and_how_they_showed_it(crew):
    desk, mary, rose = crew.desk(), crew.world.person(), crew.world.person()
    before = refused_by(crew, desk)
    assert duty(desk, crew, mary, "PIN") == SETTLED
    first = refused_by(crew, desk)
    assert duty(desk, crew, rose) == SETTLED
    second = refused_by(crew, desk)
    assert duty(desk, crew, None) == SETTLED
    after = refused_by(crew, desk)

    assert read(crew, before)["on_duty"] is None
    assert read(crew, first)["on_duty"] == {"person_id": str(mary), "checked_by": "PIN"}
    assert read(crew, second)["on_duty"] == {"person_id": str(rose), "checked_by": None}
    assert read(crew, after)["on_duty"] is None


def test_one_phone_says_nothing_about_another(crew):
    desk, other = crew.desk(), crew.desk()
    duty(desk, crew, crew.world.person(), "PIN")
    assert read(crew, refused_by(crew, other))["on_duty"] is None


@pytest.mark.parametrize(
    "said",
    [
        {"person_id": None, "checked_by": "PIN"},
        {"person_id": "mary", "checked_by": None},
        {"person_id": str(UUID(int=7)), "checked_by": "OWNER"},
        {"person_id": str(UUID(int=7)), "checked_by": "PIN", "pin": "7391"},
        {"person_id": str(UUID(int=7))},
    ],
)
def test_what_does_not_fit_is_set_aside_and_stops_nothing(crew, said):
    desk = crew.desk()
    answer = crew.send(desk, desk.device.record_unchecked("ON_DUTY", said), crew.beat(desk))
    assert crew.outcomes(answer) == [("QUARANTINED", "MALFORMED"), *SETTLED]


def test_a_server_that_reads_it_says_so(crew):
    desk = crew.desk()
    assert "ON_DUTY" in crew.send(desk, crew.beat(desk))["accepts"]
