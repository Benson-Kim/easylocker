"""A staff session that nobody uses ends after an hour. The others go on."""

from datetime import timedelta

import pytest
from devdb.identity import refusal

ENDED = (401, "unauthenticated")
HOUR = timedelta(hours=1)
SECOND = timedelta(seconds=1)


@pytest.fixture
def service(limited):
    """With the real rest, and no limits on codes, which these tests are not about."""
    rest = limited.identity.rest
    limited.lift_limits()
    limited.rest_for(rest)
    return limited


def test_an_hour_without_use_ends_it(service, admin) -> None:
    assert admin.get("/session").status_code == 200
    service.clock.advance(HOUR - SECOND)
    assert admin.get(admin.members).status_code == 200
    service.clock.advance(HOUR)
    for _ in range(2):
        assert refusal(admin.get("/session")) == ENDED
    assert refusal(admin.send("POST", "/session/sign-out")) == ENDED


def test_a_working_day_goes_on_and_still_ends(service, admin) -> None:
    for _ in range(15):
        assert admin.get("/session").status_code == 200
        service.clock.advance(timedelta(minutes=45))
    assert admin.get("/session").status_code == 200
    service.clock.advance(timedelta(minutes=45))
    assert refusal(admin.get("/session")) == ENDED


def test_one_that_was_never_used_counts_from_its_start(service, admin) -> None:
    fresh = service.sign_in_staff(admin.email, admin.phone)
    service.clock.advance(HOUR)
    assert refusal(fresh.get("/session")) == ENDED


def test_another_sign_in_of_the_same_person_does_not_keep_it(service, admin) -> None:
    left_open = service.sign_in_again(admin)
    for _ in range(2):
        service.clock.advance(timedelta(minutes=30))
        admin.session()
    assert refusal(left_open.get("/session")) == ENDED


def test_sellers_and_riders_keep_theirs(service, admin) -> None:
    seller, rider = service.seller(admin), service.join(admin, "rider")
    service.clock.advance(timedelta(days=6))
    assert seller.get("/session").status_code == rider.get("/session").status_code == 200


def test_a_sign_in_from_before_counts_from_its_next_use(service, admin, database) -> None:
    with database.cluster.connect_admin(database.name) as connection:
        connection.execute("UPDATE session SET last_used_at = NULL")
    service.clock.advance(timedelta(hours=2))
    assert admin.get("/session").status_code == 200
    service.clock.advance(HOUR)
    assert refusal(admin.get("/session")) == ENDED


def test_the_last_use_is_written_once_a_minute(service, admin, query) -> None:
    def written():
        return query("SELECT max(last_used_at) FROM session")[0][0]

    admin.session()
    first = written()
    service.clock.advance(timedelta(seconds=30))
    admin.session()
    assert written() == first
    service.clock.advance(timedelta(seconds=30))
    admin.session()
    assert written() == service.clock.now()
