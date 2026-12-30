"""More time to collect, asked for on the recipient's page. The command has tests of its own."""

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta

import pytest
from devdb.identity import done, refusal
from devdb.post import Post

PATH = "/more-time"
BUYER = "5678"
GIVEN = "SELECT count(*) FROM audit_entry WHERE action = 'parcel.more_time_given'"


@pytest.fixture
def post(trip) -> Post:
    post = Post(trip.market.service, trip.road.inbox)
    trip.road._consumers = post.consumers
    return post


@pytest.fixture
def waiting(trip, post) -> str:
    parcel = trip.at_point(trip.book())
    post.arrive()
    post.clear()
    return parcel


def offer(opened):
    return done(opened.send("GET", PATH))


def ask(opened, last_day):
    return opened.send("POST", PATH, {"last_day": last_day})


def until(opened) -> str:
    return done(opened.send("GET", "/parcel"))["wait"]["until"]


def moment(text: str) -> datetime:
    return datetime.fromisoformat(text.replace("Z", "+00:00"))


def test_the_page_offers_a_day_and_pressing_moves_it(post, waiting, buyer, query) -> None:
    opened = buyer(waiting)
    shown = offer(opened)
    assert (shown["last_day"], shown["times_left"]) == (until(opened), 2)
    assert (shown["was_given"], shown["not_possible"]) == (False, None)
    assert done(ask(opened, shown["last_day"])) == {"done": True}
    assert until(opened) == shown["new_last_day"]
    after = offer(opened)
    assert (after["was_given"], after["times_left"]) == (True, 1)
    post.work()
    assert len(post.to(BUYER)) == 1
    [(facts,)] = query("SELECT snapshot FROM audit_entry WHERE action = 'parcel.more_time_given'")
    assert facts["asked_by"] == "recipient_on_the_page"


def test_two_browsers_and_two_presses_add_it_once(waiting, buyer, query) -> None:
    browsers = [buyer(waiting) for _ in range(3)]
    seen = offer(browsers[0])["last_day"]
    with ThreadPoolExecutor(3) as pool:
        answers = list(pool.map(lambda opened: ask(opened, seen), browsers))
    assert [answer.status_code for answer in answers] == [200] * 3
    assert ask(browsers[0], seen).status_code == 200
    assert query(GIVEN) == [(1,)]


def test_after_the_most_the_page_says_so_and_pressing_changes_nothing(waiting, buyer) -> None:
    opened = buyer(waiting)
    for _ in range(2):
        done(ask(opened, offer(opened)["last_day"]))
    last = until(opened)
    shown = offer(opened)
    assert (shown["not_possible"], shown["was_given"]) == ("no_more_time", True)
    assert (shown["last_day"], shown["new_last_day"], shown["times_left"]) == (None, None, 0)
    assert refusal(ask(opened, last)) == (409, "no_more_time")
    assert until(opened) == last


def test_before_it_is_there_and_after_it_goes_back_there_is_none(
    trip, post, buyer, waiting
) -> None:
    on_its_way = buyer(trip.book())
    assert offer(on_its_way)["not_possible"] == "not_waiting"
    opened = buyer(waiting)
    trip.clock.advance(moment(until(opened)) - trip.clock.now() + timedelta(minutes=3))
    assert trip.expire() == 1
    assert offer(opened)["not_possible"] == "goes_back"
    now = trip.clock.now().isoformat()
    assert refusal(ask(opened, now)) == (409, "goes_back")


def test_the_digits_are_needed_and_a_link_is_not_enough(trip, waiting, browser) -> None:
    token = done(trip.seller.send("POST", f"/parcels/{waiting}/buyer-links", {}))["link_token"]
    reader = browser()
    done(reader.open_link(token))
    assert refusal(reader.send("GET", PATH)) == (403, "digits_needed")
    assert refusal(ask(reader, trip.clock.now().isoformat())) == (403, "digits_needed")
    assert refusal(browser().send("GET", PATH))[0] == 401


@pytest.mark.parametrize("last_day", ["soon", "2026-12-29T10:00:00", None])
def test_a_day_that_is_none_is_refused(waiting, buyer, last_day) -> None:
    assert ask(buyer(waiting), last_day).status_code == 422


def test_a_day_that_was_never_on_a_screen_wins_nothing(waiting, buyer, query) -> None:
    """A later one is only a day that is not over yet, and an earlier one has moved already."""
    opened = buyer(waiting)
    first = moment(until(opened))
    done(ask(opened, (first - timedelta(days=1)).isoformat()))
    assert query(GIVEN) == [(0,)]
    for _ in range(4):
        ask(opened, (first + timedelta(days=300)).isoformat())
    assert query(GIVEN) == [(2,)]
