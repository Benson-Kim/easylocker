"""What the recipient reads about their own parcel, and what nobody reads about it."""

import json
from datetime import datetime, timedelta

import pytest
from devdb.identity import done, refusal
from devdb.places import EVERY_DAY
from devdb.post import Post

APPLIED = ("APPLIED", None)
DIGITS = "5678"


@pytest.fixture
def read(buyer):
    return lambda parcel: done(buyer(parcel).send("GET", "/parcel"))


def link_for(trip, parcel) -> str:
    return done(trip.seller.send("POST", f"/parcels/{parcel}/buyer-links", {}))["link_token"]


def kinds(page) -> list[str]:
    return [step["kind"] for step in page["steps"]]


def moment(text: str) -> datetime:
    return datetime.fromisoformat(text.replace("Z", "+00:00"))


def hours(trip, location, weekly, exceptions=()) -> None:
    body = {"version": 2, "weekly": weekly, "exceptions": list(exceptions)}
    path = f"/locations/{location}/opening-hours"
    body["version"] = done(trip.market.operations.get(path))["version"]
    done(trip.market.operations.send("PUT", path, body))


def out_for_a_door(trip, **changes) -> str:
    parcel = trip.at_hub(trip.book_to_door(**changes))
    trip.rider.take(parcel, trip.hub_desk.holder)
    assert trip.rider.sync() == [APPLIED]
    return parcel


def in_vain(trip, parcel, reason) -> None:
    fields = {"parcel_id": parcel, "leg_id": None, "reason": reason}
    trip.rider.device.record_unchecked("ATTEMPT_FAILED", fields)
    assert trip.rider.sync() == [APPLIED]


def refuse(phone, parcel, reason="NOT_ORDERED") -> None:
    phone.device.record_unchecked("RECIPIENT_REFUSED", {"parcel_id": parcel, "reason": reason})
    assert phone.sync()[-1] == APPLIED


def test_the_story_of_a_parcel_up_to_the_shop(trip, read) -> None:
    parcel = trip.book()
    page = read(parcel)
    assert (page["status"], page["seller"], page["contents"]) == (
        "READY",
        "Mama Mboga",
        "Leather shoes",
    )
    assert (kinds(page), page["wait"], page["expected_on"]) == (["BOOKED"], None, None)

    trip.at_hub(parcel)
    page = read(parcel)
    assert page["status"] == "AT_HUB"
    assert kinds(page) == ["AT_HUB", "COLLECTED", "BOOKED"]
    assert page["steps"][0]["spot"]["area"]
    assert page["expected_on"] is not None

    trip.rider.take(parcel, trip.hub_desk.holder)
    trip.rider.sync()
    trip.shop.take(parcel, trip.rider.holder)
    trip.shop.sync()
    page = read(parcel)
    assert (page["status"], page["is_code_locked"]) == ("AT_POINT", False)
    assert kinds(page)[:3] == ["AT_POINT", "LEFT_FOR", "AT_HUB"]
    assert page["place"]["area"] == "Westlands"
    assert moment(page["wait"]["until"]) > trip.clock.now()
    assert (page["door"], page["expected_on"], page["place"]["gives_out"]) == (None, None, True)


def test_only_what_is_the_recipients_business_is_in_the_answer(trip, buyer) -> None:
    trip.take_pay_on_delivery()
    parcel = trip.at_point(trip.book(pay_on_delivery="500"))
    opened = buyer(parcel)
    answers = [opened.send("GET", path).text for path in ("/parcel", "/code", "", "/glimpse")]
    known = trip.road.parcel(parcel)
    code = trip.road.code_on_file(parcel, "handover")
    secrets = [
        code,
        DIGITS,
        "712345678",
        "Achieng",
        "3000.00",
        "55501",
        parcel,
        trip.point,
        trip.hub,
        trip.seller.organisation_id,
        trip.shop.id,
        trip.rider.id,
        trip.rider.holder.id,
        str(known["id"]),
    ]
    for text in answers:
        for secret in secrets:
            assert secret not in text


def test_nobody_reads_it_who_was_not_let_in(trip, browser, buyer) -> None:
    parcel = trip.at_point(trip.book())
    link = link_for(trip, parcel)
    first, second = browser(), browser()
    done(first.open_link(link))
    done(second.open_link(link))
    assert (first.standing, second.standing) == ("reader", "link")
    for method, path in (
        ("GET", "/parcel"),
        ("GET", "/code"),
        ("POST", "/code"),
        ("POST", "/accept"),
    ):
        body = {} if method == "POST" else None
        assert refusal(browser().send(method, path, body)) == (401, "open_your_parcel_first")
        assert refusal(second.send(method, path, body)) == (403, "digits_needed")
    assert done(first.send("GET", "/parcel"))["status"] == "AT_POINT"


def test_one_browser_reads_the_parcel_it_opened_last_and_no_other(trip, buyer) -> None:
    mine, other = trip.book(), trip.book(contents="A red kettle")
    opened = buyer(mine)
    token = opened.token
    done(opened.open(trip.road.parcel(other)["tracking_number"], DIGITS))
    assert done(opened.send("GET", "/parcel"))["contents"] == "A red kettle"
    opened.token = token
    assert refusal(opened.send("GET", "/parcel")) == (401, "open_your_parcel_first")


def test_yes_it_is_mine_is_kept_once(trip, buyer, query) -> None:
    parcel = trip.book()
    opened = buyer(parcel)
    assert done(opened.send("GET", "/parcel"))["accepted_at"] is None
    done(opened.send("POST", "/accept", {}, key="a" * 32))
    said_at = done(opened.send("GET", "/parcel"))["accepted_at"]
    trip.clock.advance(timedelta(minutes=5))
    done(opened.send("POST", "/accept", {}, key="a" * 32))
    done(buyer(parcel).send("POST", "/accept", {}))
    assert done(opened.send("GET", "/parcel"))["accepted_at"] == said_at
    noted = "SELECT count(*) FROM audit_entry WHERE action = 'parcel.accepted_by_recipient'"
    assert query(noted) == [(1,)]
    trip.at_hub(parcel)
    assert refusal(opened.send("POST", "/accept", {})) == (409, "already_left")


def test_the_same_key_of_two_people_is_two_requests(trip, buyer) -> None:
    mine, theirs = trip.book(), trip.book()
    for parcel in (mine, theirs):
        opened = buyer(parcel)
        done(opened.send("POST", "/accept", {}, key="b" * 32))
        assert done(opened.send("GET", "/parcel"))["accepted_at"] is not None


def test_a_shop_that_is_closed_is_not_silent_and_one_that_is_open_is(trip, read) -> None:
    parcel = trip.at_point(trip.book())
    assert read(parcel)["place"]["is_silent"] is False
    heard = moment(read(parcel)["place"]["last_heard_at"])
    trip.clock.advance(timedelta(hours=5))
    place = read(parcel)["place"]
    assert (place["is_silent"], moment(place["last_heard_at"])) == (True, heard)

    trip.sign_staff_in()
    hours(trip, trip.point, [{"weekday": 0, "opens": "08:00", "closes": "09:00"}])
    assert read(parcel)["place"]["is_silent"] is False


def test_the_hours_of_two_weeks_with_a_day_of_their_own(trip, read) -> None:
    parcel = trip.at_point(trip.book())
    today = trip.clock.now().date()
    closed, short = today + timedelta(days=2), today + timedelta(days=4)
    exceptions = [
        {"on_date": f"{closed}", "hours": None},
        {"on_date": f"{short}", "hours": {"opens": "09:00", "closes": "12:30"}},
    ]
    hours(trip, trip.point, EVERY_DAY, exceptions)
    days = {day["on"]: day for day in read(parcel)["place"]["days"]}
    assert len(days) == 14
    assert min(days) == f"{today}"
    assert days[f"{closed}"] == {"on": f"{closed}", "hours": [], "is_unusual": True}
    assert days[f"{short}"]["hours"] == [{"opens": "09:00", "closes": "12:30"}]
    assert days[f"{today}"]["hours"] == [{"opens": "00:00", "closes": "00:00"}]


def test_a_shop_out_of_use_stops_the_clock_and_says_so(trip, read) -> None:
    parcel = trip.at_point(trip.book())
    before = moment(read(parcel)["wait"]["until"])
    trip.clock.advance(timedelta(hours=1))
    engineer = trip.market.service.join(trip.market.admin, "maintenance")
    version = done(engineer.get(f"/locations/{trip.point}"))["version"]
    done(engineer.send("POST", f"/locations/{trip.point}/report-fault", {"version": version}))
    since = trip.clock.now()
    trip.clock.advance(timedelta(days=9))
    page = read(parcel)
    left = -((since - before) // timedelta(days=1))
    assert (page["place"]["gives_out"], moment(page["place"]["out_since"])) == (False, since)
    assert page["wait"] == {"until": None, "days_left": left}
    assert page["status"] == "AT_POINT"


def test_what_only_the_rider_says_is_marked_and_later_is_in_doubt(trip, read) -> None:
    parcel = trip.at_hub(trip.book())
    trip.rider.take(parcel, trip.hub_desk.holder)
    trip.rider.give(parcel, trip.shop.holder)
    assert set(trip.rider.sync()) == {APPLIED}
    trip.road.work()
    page = read(parcel)
    assert (page["status"], page["is_in_doubt"]) == ("AT_POINT", False)
    assert [step["is_confirmed"] for step in page["steps"][:2]] == [False, True]

    trip.clock.advance(timedelta(hours=25))
    trip.road.run_job("custody.alert_unconfirmed")
    assert read(parcel)["is_in_doubt"] is True


@pytest.mark.parametrize("reason", ["NOT_ANSWERING", "LEFT_EARLY", "UNSAFE"])
def test_a_visit_in_vain_says_why_as_the_rider_wrote_it(trip, read, reason) -> None:
    parcel = out_for_a_door(trip)
    assert read(parcel)["missed"] is None
    in_vain(trip, parcel, reason)
    page = read(parcel)
    assert page["missed"]["reason"] == reason
    assert moment(page["missed"]["at"]) <= trip.clock.now()
    assert kinds(page)[0] == "TRIED"
    assert page["door"]["area"] == "Westlands"


def test_a_refusal_that_somebody_else_wrote_is_told(trip, read) -> None:
    parcel = trip.at_point(trip.book())
    refuse(trip.shop, parcel)
    page = read(parcel)
    assert (page["status"], kinds(page)[0]) == ("EXPIRED", "REFUSED")
    assert moment(page["refusal"]["at"]) <= trip.clock.now()
    assert page["refusal"]["by_themselves"] is False


def test_goods_that_stay_shut_are_named(trip, read) -> None:
    assert read(trip.book())["sealed_goods"] is None
    assert read(trip.book(sealed_goods="COSMETICS"))["sealed_goods"] == "COSMETICS"


def test_nobody_is_asked_to_pay_twice(trip, read) -> None:
    trip.take_pay_on_delivery()
    assert read(trip.book())["money"] is None
    parcel = trip.at_point(trip.book(pay_on_delivery="500"))
    assert read(parcel)["money"] == {"amount": "500.00", "currency": "KES", "state": "to_pay"}
    trip.paid_by_word(parcel, trip.shop)
    assert read(parcel)["money"]["state"] == "said_paid"
    done(trip.answer(parcel, "confirm"))
    assert read(parcel)["money"]["state"] == "settled"


def test_the_last_day_is_not_told_while_the_time_stands_still(trip, read) -> None:
    trip.take_pay_on_delivery()
    parcel = trip.at_point(trip.book(pay_on_delivery="500"))
    until = moment(read(parcel)["wait"]["until"])
    trip.paid_by_word(parcel, trip.shop)
    trip.clock.advance(timedelta(minutes=20))
    trip.chase()
    page = read(parcel)
    assert page["wait"]["until"] is None
    assert page["wait"]["days_left"] == -((trip.clock.now() - until) // timedelta(days=1))


def test_what_goes_back_is_waiting_for_nobody(trip, post, read) -> None:
    parcel = trip.at_point(trip.book())
    refuse(trip.shop, parcel)
    post.work()
    post.arrive()
    trip.clock.advance(timedelta(minutes=61))
    trip.sign_staff_in()
    done(trip.ask_back(parcel))
    page = read(parcel)
    assert page["goes_back"] is True
    assert (page["wait"], page["refusal"], page["missed"]) == (None, None, None)


def test_what_an_earlier_number_said_is_not_said_by_the_new_one(trip, buyer) -> None:
    parcel = trip.book()
    done(buyer(parcel).send("POST", "/accept", {}))
    trip.clock.advance(timedelta(minutes=1))
    Post(trip.market.service).correct_phone(parcel, "0722999111")
    opened = buyer(parcel, "9111")
    assert done(opened.send("GET", "/parcel"))["accepted_at"] is None
    done(opened.send("POST", "/accept", {}))
    assert done(opened.send("GET", "/parcel"))["accepted_at"] is not None


def test_every_answer_carries_its_time(trip, read) -> None:
    page = read(trip.book())
    assert moment(page["as_of"]) == trip.clock.now()
    assert json.dumps(page)
