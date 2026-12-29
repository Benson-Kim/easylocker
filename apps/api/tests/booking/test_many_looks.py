"""One person cannot copy every recipient. Their colleagues hear of it before they are stopped."""

from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from uuid import uuid4

import pytest
from devdb.identity import done, refusal
from devdb.written import without_random

from app.features.identity.domain.notices import Notice
from app.shared.rate_limits import LocalRateLimiter, SharedRateLimiter

TOO_MANY = (429, "too_many_parcels")


@pytest.fixture
def desk(trip):
    """20 looks tell the others, 50 are the most."""
    trip.market.set("staff.looks_told_after", 20)
    trip.market.set("staff.looks_at_most", 50)
    trip.market.service.app.state.rate_limiter = LocalRateLimiter(trip.clock)
    return trip


def look(person, times):
    """At different parcels, whether or not they exist."""
    return [person.get(f"/parcels/{uuid4()}").status_code for _ in range(times)]


def notices(trip, person=None, kind="many_parcels"):
    page = done((person or trip.market.operations).get("/staff-notices?seen=false"))
    return [item for item in page["items"] if item["kind"] == kind]


def in_a_day(trip):
    return notices(trip, kind="many_parcels_in_a_day")


def refused(answer):
    assert refusal(answer) == TOO_MANY
    return int(answer.headers["Retry-After"])


def test_what_was_refused_is_refused_again(desk) -> None:
    parcels, support = [desk.book() for _ in range(3)], desk.support()
    look(support, 50)
    with ThreadPoolExecutor(8) as pool:
        together = [f"/parcels/{parcel}" for parcel in parcels] * 8
        assert {answer.status_code for answer in pool.map(support.get, together)} == {429}
    for parcel in parcels * 2:
        assert refused(support.get(f"/parcels/{parcel}")) == 3600
        assert refused(support.get(f"/parcels/{parcel}/access-grants")) == 3600

    desk.clock.advance(timedelta(hours=1))
    for parcel in parcels:
        done(support.get(f"/parcels/{parcel}"))


def test_two_servers_with_one_redis_refuse_it_again_too(desk, redis_server) -> None:
    redis, _, _ = redis_server
    servers = [SharedRateLimiter(redis, desk.clock, b"k" * 32) for _ in range(2)]
    state = desk.market.service.app.state
    parcel, support = desk.book(), desk.support()
    codes = []
    for turn in range(54):
        state.rate_limiter = servers[turn % 2]
        path = f"/parcels/{parcel if turn >= 50 else uuid4()}"
        codes.append(support.get(path).status_code)
    assert codes == [404] * 50 + [429] * 4


def test_staff_ask_for_a_number_by_itself(desk, query) -> None:
    parcel, support = desk.book(), desk.support()
    path = f"/parcels/{parcel}"
    theirs = done(desk.seller.get(path))["recipient"]
    assert theirs["contact_withheld"] is False
    hidden = {"phone": None, "email": None, "contact_withheld": True}
    seen = support.get(path)
    assert done(seen)["recipient"] == theirs | hidden
    stale = support.send("POST", f"{path}/return", {"version": 999, "staff_reason": "DAMAGED"})
    for answer in (seen, stale, support.get("/parcels"), support.get("/pay-on-delivery")):
        assert theirs["phone"][-9:] not in without_random(answer.text)

    shown = done(support.get(f"{path}/recipient-contact"))
    assert (shown["phone"], shown["email"]) == (theirs["phone"], theirs["email"])
    done(desk.seller.get(f"{path}/recipient-contact"))
    me = support.session()["person"]["id"]
    kept = query(
        "SELECT actor_id::text, snapshot->'records'->>0 FROM audit_entry"
        " WHERE action = 'parcels.disclosed' AND snapshot->>'view' = 'contact'"
    )
    assert kept == [(me, parcel)]

    other = desk.book()
    look(support, 48)
    for _ in range(2):
        refused(support.get(f"/parcels/{other}/recipient-contact"))
    done(support.get(f"{path}/recipient-contact"))
    assert len(query("SELECT 1 FROM audit_entry WHERE snapshot->>'view' = 'contact'")) == 2


def test_only_as_many_as_are_left_are_answered_at_the_same_moment(desk) -> None:
    parcels, support = [desk.book() for _ in range(6)], desk.support()
    look(support, 48)
    with ThreadPoolExecutor(6) as pool:
        paths = [f"/parcels/{parcel}" for parcel in parcels]
        codes = [answer.status_code for answer in pool.map(support.get, paths)]
    assert sorted(codes) == [200, 200, 429, 429, 429, 429]
    again = [support.get(path).status_code for path in paths]
    assert again == codes


def test_a_list_counts_each_name_on_it_once_an_hour(desk) -> None:
    for _ in range(7):
        desk.book()
    support = desk.support()
    for _ in range(5):
        assert len(done(support.get("/parcels"))["items"]) == 7
        done(support.get("/pay-on-delivery"))
    look(support, 13)
    assert notices(desk) == []
    look(support, 1)
    assert len(notices(desk)) == 1

    look(support, 29)
    for _ in range(2):
        assert len(done(support.get("/parcels"))["items"]) == 7
    desk.book()
    for path in ("/parcels", "/parcels?limit=100", "/parcels?search=Achieng"):
        refused(support.get(path))


def test_a_page_for_staff_is_short(desk, monkeypatch) -> None:
    monkeypatch.setattr("app.shared.http.looks.MOST_NAMES_ON_A_PAGE", 3)
    for _ in range(4):
        desk.book()
    page = done(desk.support().get("/parcels?limit=100"))
    assert (len(page["items"]), page["next_cursor"] is None) == (3, False)
    assert len(done(desk.seller.get("/parcels?limit=100"))["items"]) == 4


def test_a_search_in_vain_counts_once(desk) -> None:
    support = desk.support()
    for _ in range(3):
        assert done(support.get("/parcels?search=0799000111"))["items"] == []
    look(support, 49)
    for _ in range(2):
        refused(support.get("/parcels?search=0799000222"))
    assert done(support.get("/parcels?search=0799000111"))["items"] == []


def test_just_under_the_line_all_day_is_seen(desk) -> None:
    desk.market.set("staff.day_looks_told_after", 60)
    desk.market.set("staff.day_looks_at_most", 100)
    support = desk.support()

    def hour(times):
        nonlocal support
        desk.clock.advance(timedelta(hours=1))
        support = desk.market.service.sign_in_again(support)
        return look(support, times)

    for _ in range(3):
        hour(20)
    desk.sign_staff_in()
    assert in_a_day(desk) == []
    hour(20), hour(20)
    desk.sign_staff_in()
    assert len(in_a_day(desk)) == 1
    assert notices(desk) == []

    assert hour(1) == [429]
    assert refused(support.get(f"/parcels/{uuid4()}")) == 19 * 3600


def test_the_others_are_told_long_before_anything_is_refused(desk) -> None:
    support = desk.support()
    assert set(look(support, 20)) == {404}
    assert notices(desk) == []

    assert set(look(support, 30)) == {404}
    [notice] = notices(desk)
    assert notice["person_name"] == "New Person"

    refused = support.get(f"/parcels/{uuid4()}")
    assert refusal(refused) == TOO_MANY
    assert int(refused.headers["Retry-After"]) == 3600
    assert refusal(support.get("/parcels?search=0712345678")) == TOO_MANY
    assert len(notices(desk)) == 1

    desk.clock.advance(timedelta(hours=1))
    assert set(look(support, 1)) == {404}


def test_who_helps_a_caller_goes_on_with_what_is_open(desk) -> None:
    parcel, support = desk.book(), desk.support()
    paths = (f"/parcels/{parcel}", f"/parcels/{parcel}/access-grants")
    done(support.get(paths[0]))
    look(support, 50)
    assert look(support, 1) == [429]
    for path in paths * 5:
        assert support.get(path).status_code == 200


def test_one_parcel_over_and_over_counts_in_the_end(desk) -> None:
    parcel, support = desk.book(), desk.support()
    answers = [support.get(f"/parcels/{parcel}").status_code for _ in range(90)]
    assert answers.count(200) == 80
    assert answers[-10:] == [429] * 10


def test_it_is_one_count_for_a_person_with_two_sign_ins(desk) -> None:
    support = desk.support()
    other = desk.market.service.sign_in_again(support)
    look(support, 25), look(other, 25)
    assert look(support, 1) == look(other, 1) == [429]
    assert look(desk.support(), 1) == [404]


def test_the_message_and_the_page_reach_somebody_else(desk) -> None:
    operations, service = desk.market.operations, desk.market.service
    look(operations, 21)
    assert notices(desk, operations) == []
    [notice] = notices(desk, desk.market.admin)
    path = f"/staff-notices/{notice['id']}/seen"
    assert refusal(operations.send("POST", path, {"version": 1})) == (403, "about_yourself")
    done(desk.market.admin.send("POST", path, {"version": 1}))

    service.deliver_codes()
    told = {phone for phone, kind in service.phone.notices if kind is Notice.MANY_PARCELS}
    assert desk.market.admin.phone in told
    assert operations.phone not in told


def test_a_seller_is_not_counted(desk) -> None:
    assert set(look(desk.seller, 60)) == {404}
    assert notices(desk) == []


def test_two_people_change_these_numbers(desk) -> None:
    body = {"version": 1, "value": 9000}
    alone = desk.market.operations.send("PUT", "/settings/staff.looks_at_most", body)
    assert refusal(alone) == (409, "second_person_needed")
