"""How somebody without an account gets to their own parcel, and to no other."""

import logging
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

import pytest
from devdb.buyers import Browser
from devdb.identity import done, refusal
from fastapi.testclient import TestClient

from app.features.buyers.router import ROUTERS
from app.features.buyers.wiring import FORGET_VISITS
from app.shared.http.looks import look_at_list, look_at_parcel
from app.shared.rate_limits import LocalRateLimiter
from easylocker_rules import generate_tracking_number

DIGITS = "5678"
WRONG = "8765"
NUMBERS = iter(range(10**6))


@pytest.fixture
def seller(market):
    return market.seller()


@pytest.fixture
def parcel(market, seller):
    return done(seller.send("POST", "/parcels", market.to_point(seller, market.place())))


@pytest.fixture
def number(parcel) -> str:
    return parcel["tracking_number"]


@pytest.fixture
def limits(market):
    market.service.app.state.rate_limiter = LocalRateLimiter(market.service.clock)


@pytest.fixture
def browser(market):
    """Each has an address of its own unless it is given one."""

    def new(address: str | None = None) -> Browser:
        address = address or f"10.0.{next(NUMBERS) % 250}.{next(NUMBERS) % 250}"
        return Browser(TestClient(market.service.app, client=(address, 50_000)))

    return new


def unknown_number() -> str:
    digits = iter(f"{next(NUMBERS):012d}")
    return generate_tracking_number(lambda _: int(next(digits)))


def link_for(seller, parcel) -> str:
    made = done(seller.send("POST", f"/parcels/{parcel['id']}/buyer-links", {}))
    return made["link_token"]


def test_the_number_and_the_last_digits_open_the_parcel(browser, number) -> None:
    buyer = browser()
    assert buyer.standing == "nobody"
    opened = done(buyer.open(number, DIGITS))
    assert (opened["result"], opened["standing"]) == ("matched", "owner")
    assert buyer.standing == "owner"


def test_the_number_may_come_with_the_words_around_it(browser, number) -> None:
    spaced = f"{number[:4]} {number[4:8]} {number[8:]}"
    for text in (spaced, f"Mama Mboga: parcel {spaced} for you is on its way. Code 482916."):
        assert done(browser().open(text, DIGITS))["result"] == "matched"


def test_what_holds_no_number_is_said_to_be_so_and_costs_no_try(browser, limits, number) -> None:
    buyer = browser()
    for _ in range(12):
        assert refusal(buyer.open("parcel 44156", DIGITS)) == (422, "invalid_number")
    assert done(buyer.open(number, DIGITS))["result"] == "matched"


def answers(buyer, number, digits, tries=6):
    given = [buyer.open(number, digits) for _ in range(tries)]
    return [
        (one.status_code, one.headers.get("Retry-After"), {**one.json(), "error": None})
        if one.is_success
        else (one.status_code, one.headers.get("Retry-After"), one.json()["error"]["code"])
        for one in given
    ]


def test_unknown_and_wrong_are_one_answer_from_the_first_try_to_the_lock(
    browser, limits, number
) -> None:
    wrong = answers(browser(), number, WRONG)
    unknown = answers(browser(), unknown_number(), WRONG)
    assert wrong == unknown
    assert [one[2]["tries_left"] for one in wrong[:4]] == [4, 3, 2, 1]
    assert [(one[0], one[2]) for one in wrong[4:]] == [(429, "too_many_tries")] * 2


def test_the_right_digits_do_not_open_a_locked_number(browser, limits, market, number) -> None:
    buyer = browser()
    answers(buyer, number, WRONG)
    assert refusal(buyer.open(number, DIGITS)) == (429, "too_many_tries")
    market.service.clock.advance(timedelta(minutes=16))
    assert done(buyer.open(number, DIGITS))["result"] == "matched"


def test_a_number_can_be_guessed_ten_times_a_day_from_all_places_together(
    browser, limits, market, number
) -> None:
    given = [browser().open(number, WRONG).status_code for _ in range(12)]
    assert given == [200] * 9 + [429] * 3
    market.service.clock.advance(timedelta(hours=23))
    assert browser().open(number, WRONG).status_code == 429
    market.service.clock.advance(timedelta(hours=2))
    assert browser().open(number, WRONG).status_code == 200


def test_tries_at_the_same_moment_are_counted_one_by_one(browser, limits, number) -> None:
    buyers = [browser() for _ in range(30)]
    with ThreadPoolExecutor(10) as pool:
        given = list(pool.map(lambda one: one.open(number, WRONG).status_code, buyers))
    assert given.count(200) <= 9
    assert set(given) == {200, 429}


def test_one_address_is_stopped_but_serves_many_people_first(browser, limits) -> None:
    given = [browser("41.90.1.1").open(unknown_number(), WRONG).status_code for _ in range(301)]
    assert given == [200] * 300 + [429]


def test_a_flood_from_everywhere_closes_the_way_in_and_leaves_open_pages_alone(
    browser, limits, market, number, monkeypatch
) -> None:
    from app.features.buyers.commands import throttle
    from app.shared.limits import Limit

    monkeypatch.setattr(throttle, "WRONG_OVERALL", Limit("t", 20, timedelta(minutes=10)))
    inside = browser()
    done(inside.open(number, DIGITS))
    for _ in range(20):
        browser().open(unknown_number(), WRONG)
    assert refusal(browser().open(number, DIGITS)) == (429, "too_many_tries")
    assert inside.standing == "owner"
    assert inside.send("GET", "/glimpse").status_code == 200
    market.service.clock.advance(timedelta(minutes=11))
    assert done(browser().open(number, DIGITS))["result"] == "matched"


def test_a_glimpse_says_only_whether_it_moves_waits_or_ended(browser, number) -> None:
    buyer = browser()
    assert refusal(buyer.send("GET", "/glimpse")) == (401, "open_your_parcel_first")
    done(buyer.open(number, DIGITS))
    glimpse = done(buyer.send("GET", "/glimpse"))
    assert set(glimpse) == {"as_of", "progress"}
    assert glimpse["progress"] == "moving"


def test_another_parcel_in_the_same_browser_ends_the_first_visit(
    browser, market, seller, number
) -> None:
    other = done(seller.send("POST", "/parcels", market.to_point(seller, market.place())))
    buyer = browser()
    done(buyer.open(number, DIGITS))
    first = Browser(buyer.client, buyer.token)
    done(buyer.open(other["tracking_number"], DIGITS))
    assert (first.standing, buyer.standing) == ("nobody", "owner")


def test_a_wrong_try_does_not_end_the_visit_that_is_open(browser, number) -> None:
    buyer = browser()
    done(buyer.open(number, DIGITS))
    done(buyer.open(number, WRONG))
    assert buyer.standing == "owner"


def test_leaving_ends_it(browser, number) -> None:
    buyer = browser()
    done(buyer.open(number, DIGITS))
    done(buyer.send("POST", "/leave"))
    assert buyer.standing == "nobody"
    done(buyer.send("POST", "/leave"))


def test_a_visit_ends_by_itself(browser, market, number) -> None:
    buyer = browser()
    done(buyer.open(number, DIGITS))
    market.service.clock.advance(timedelta(days=13, hours=23))
    assert buyer.standing == "owner"
    market.service.clock.advance(timedelta(hours=2))
    assert buyer.standing == "nobody"


def test_ninety_days_after_it_ended_a_parcel_is_unknown(browser, market, seller, parcel) -> None:
    number = parcel["tracking_number"]
    body = {"version": 1, "reason": "CHANGED_MIND"}
    done(seller.send("POST", f"/parcels/{parcel['id']}/cancel", body))
    link = link_for(seller, parcel)
    assert done(browser().open(number, DIGITS))["result"] == "matched"
    market.service.clock.advance(timedelta(days=89))
    late = browser()
    assert done(late.open(number, DIGITS))["result"] == "matched"
    market.service.clock.advance(timedelta(days=2))
    assert late.standing == "nobody"
    assert done(browser().open(number, DIGITS))["result"] == "no_match"
    assert refusal(browser().open_link(link)) == (404, "link_not_found")


def test_a_corrected_phone_ends_every_visit_and_link_of_the_old_one(
    browser, database, seller, parcel, number
) -> None:
    link = link_for(seller, parcel)
    old = browser()
    done(old.open(number, DIGITS))
    with database.cluster.connect_admin(database.name) as connection:
        connection.execute("UPDATE parcel SET recipient_phone = '+254722999111'")
    assert old.standing == "nobody"
    assert refusal(browser().open_link(link)) == (404, "link_not_found")
    assert done(browser().open(number, DIGITS))["result"] == "no_match"
    assert done(browser().open(number, "9111"))["result"] == "matched"


def test_the_first_to_open_a_link_may_read_and_others_only_glimpse(browser, seller, parcel) -> None:
    link = link_for(seller, parcel)
    first, second = browser(), browser()
    assert done(first.open_link(link))["standing"] == "reader"
    assert done(second.open_link(link))["standing"] == "link"
    assert (first.standing, second.standing) == ("reader", "link")
    assert done(second.send("GET", "/glimpse"))["progress"] == "moving"


def test_the_first_opener_stays_the_reader_when_they_press_again(browser, seller, parcel) -> None:
    link = link_for(seller, parcel)
    first = browser()
    done(first.open_link(link))
    assert done(first.open_link(link))["standing"] == "reader"
    assert done(first.give(DIGITS))["result"] == "matched"
    assert done(first.open_link(link))["standing"] == "owner"


def test_two_at_once_make_one_reader(browser, seller, parcel) -> None:
    link = link_for(seller, parcel)
    with ThreadPoolExecutor(8) as pool:
        given = list(pool.map(lambda one: done(one.open_link(link)), [browser() for _ in range(8)]))
    assert sorted(one["standing"] for one in given) == ["link"] * 7 + ["reader"]


def test_a_look_at_a_link_opens_nothing(browser, seller, parcel) -> None:
    link = link_for(seller, parcel)
    assert browser().send("GET", f"/link?link_token={link}").status_code in {404, 405}
    assert done(browser().open_link(link))["standing"] == "reader"


def test_the_digits_make_a_reader_or_a_link_holder_the_owner(browser, seller, parcel) -> None:
    link = link_for(seller, parcel)
    for _ in range(2):
        buyer = browser()
        done(buyer.open_link(link))
        missed = done(buyer.give(WRONG))
        assert missed["result"] == "no_match"
        assert done(buyer.give(DIGITS))["standing"] == "owner"
        assert buyer.standing == "owner"


def test_whoever_locks_a_number_does_not_lock_the_first_opener_of_its_link(
    browser, limits, seller, parcel, number
) -> None:
    link = link_for(seller, parcel)
    first, second = browser(), browser()
    done(first.open_link(link))
    done(second.open_link(link))
    for _ in range(10):
        browser().open(number, WRONG)
    assert refusal(second.give(DIGITS)) == (429, "too_many_tries")
    assert done(first.give(DIGITS))["result"] == "matched"


def test_the_first_opener_can_guess_no_more_than_anybody(browser, limits, seller, parcel) -> None:
    first = browser()
    done(first.open_link(link_for(seller, parcel)))
    assert [first.give(WRONG).status_code for _ in range(6)] == [200] * 4 + [429] * 2
    assert refusal(first.give(DIGITS)) == (429, "too_many_tries")
    assert first.standing == "reader"


def test_many_links_give_nobody_more_guesses(browser, limits, seller, parcel) -> None:
    """A seller could open each of them first."""
    given = []
    for _ in range(4):
        reader = browser()
        done(reader.open_link(link_for(seller, parcel)))
        given += [reader.give(WRONG).status_code for _ in range(5)]
    assert given.count(200) <= 9


def test_digits_without_a_visit_are_not_looked_at(browser) -> None:
    assert refusal(browser().give(DIGITS)) == (401, "open_your_parcel_first")


def test_a_made_up_and_an_expired_link_are_one_answer(browser, market, seller, parcel) -> None:
    link = link_for(seller, parcel)
    made_up = browser().open_link("x" * 43)
    market.service.clock.advance(timedelta(days=31))
    expired = browser().open_link(link)
    for one in (made_up, expired):
        assert refusal(one) == (404, "link_not_found")
    assert made_up.json()["error"]["message"] == expired.json()["error"]["message"]


def test_only_the_seller_of_a_parcel_makes_its_link(market, seller, parcel) -> None:
    rival = market.seller("Duka la Pili")
    path = f"/parcels/{parcel['id']}/buyer-links"
    assert refusal(rival.send("POST", path, {})) == (404, "not_found")
    assert seller.send("POST", path, {}).status_code == 201


def test_a_buyers_token_is_no_sign_in_and_a_sign_in_no_visit(
    browser, market, seller, number
) -> None:
    buyer = browser()
    done(buyer.open(number, DIGITS))
    assert refusal(market.service.send("GET", "/parcels", token=buyer.token))[0] == 401
    assert Browser(buyer.client, seller.token).standing == "nobody"


def test_nothing_that_opens_a_parcel_is_written_down(
    browser, query, caplog, seller, parcel, number
) -> None:
    caplog.set_level(logging.DEBUG)
    link = link_for(seller, parcel)
    buyer = browser()
    done(buyer.open(number, WRONG))
    done(buyer.open(number, DIGITS))
    reader = browser()
    done(reader.open_link(link))
    logged = " ".join(str(vars(record)) for record in caplog.records)
    stored = " ".join(
        str(row)
        for kept in (
            "buyer_visit t",
            "buyer_link t",
            "audit_entry t WHERE action LIKE 'buyer%'",
            "idempotency_record t WHERE scope LIKE 'public:/my-parcel%' OR response = '{}'",
        )
        for row in query(f"SELECT row_to_json(t)::text FROM {kept}")  # noqa: S608
    )
    assert "buyer_link.made" in stored
    for secret in (number, buyer.token, reader.token, link, "+254712345678"):
        assert secret not in logged
        assert secret not in stored
    assert WRONG not in logged


def test_a_repeated_request_never_shows_a_token_again(browser, number) -> None:
    buyer = browser()
    body, key = {"number": number, "digits": DIGITS}, "the-same-key-as-before-1"
    first = buyer.send("POST", "/open", body, key=key)
    again = buyer.send("POST", "/open", body, key=key)
    assert first.status_code == 200
    assert refusal(again) == (409, "response_not_kept")
    assert first.json()["visit_token"] not in again.text


def test_old_visits_and_links_are_deleted(browser, market, query, seller, parcel, number) -> None:
    link_for(seller, parcel)
    done(browser().open(number, DIGITS))
    transactions, clock = market.service.kernel.transactions, market.service.clock
    assert FORGET_VISITS.run(transactions, clock) == 0
    clock.advance(timedelta(days=40))
    assert FORGET_VISITS.run(transactions, clock) == 2
    assert query(
        "SELECT (SELECT count(*) FROM buyer_visit), (SELECT count(*) FROM buyer_link)"
    ) == [(0, 0)]


def test_buyers_do_not_use_up_what_staff_may_look_at() -> None:
    counted = {look_at_list, look_at_parcel}
    for router in ROUTERS:
        for route in router.routes:
            assert not counted & {needed.call for needed in route.dependant.dependencies}
