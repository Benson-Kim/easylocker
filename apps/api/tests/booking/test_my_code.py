"""Asking for the code again. It costs money, wakes a phone, and is never shown."""

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from uuid import UUID, uuid4

import pytest
from devdb.identity import done, refusal
from devdb.post import Post
from devdb.road import another_code

from app.features.messages.domain.failure import Failure
from app.features.messages.domain.kinds import Wish
from app.features.messages.domain.message import Refused
from app.features.messages.wiring import tell_phone_check
from app.shared.request_context import Actor, RequestContext


@pytest.fixture
def post(trip) -> Post:
    post = Post(trip.market.service, trip.road.inbox)
    trip.road._consumers = post.consumers
    return post


@pytest.fixture
def parcel(trip, post) -> str:
    """At the shop, and its recipient was sent the code a while ago."""
    waiting = trip.at_point(trip.book())
    post.arrive()
    trip.clock.advance(timedelta(minutes=10))
    return waiting


def state(opened):
    return done(opened.send("GET", "/code"))


def codes(trip, parcel) -> list[str]:
    trip.road.work()
    return trip.road.inbox.codes(parcel, "handover")


def moment(text: str) -> datetime:
    return datetime.fromisoformat(text.replace("Z", "+00:00"))


def test_the_same_code_goes_to_the_phone_on_the_parcel(trip, post, parcel, buyer) -> None:
    opened = buyer(parcel)
    assert state(opened)["kind"] == "ready"
    before = codes(trip, parcel)
    done(opened.send("POST", "/code", {}))
    asked = trip.clock.now()
    assert codes(trip, parcel) == before * 2
    assert post.one.taken[-1].to == "+254712345678"
    shown = state(opened)
    assert (shown["kind"], shown["arrival"], shown["is_another"]) == ("sent", "not_said", False)
    assert moment(shown["sent_at"]) == asked
    assert shown["is_for_a_place"] is True
    post.arrive()
    assert state(opened)["arrival"] == "arrived"
    trip.clock.advance(timedelta(minutes=31))
    assert state(opened)["kind"] == "ready"


def test_the_first_who_opened_a_link_may_ask_too(trip, parcel, browser) -> None:
    link = done(trip.seller.send("POST", f"/parcels/{parcel}/buyer-links", {}))["link_token"]
    reader = browser()
    done(reader.open_link(link))
    done(reader.send("POST", "/code", {}))
    assert len(codes(trip, parcel)) == 2


def test_presses_close_together_send_one(trip, parcel, buyer) -> None:
    opened, other = buyer(parcel), buyer(parcel)
    done(opened.send("POST", "/code", {}, key="k" * 32))
    done(opened.send("POST", "/code", {}, key="k" * 32))
    done(opened.send("POST", "/code", {}))
    done(other.send("POST", "/code", {}))
    assert len(codes(trip, parcel)) == 2


def test_presses_at_the_same_moment_send_one(trip, parcel, buyer) -> None:
    several = [buyer(parcel) for _ in range(8)]
    with ThreadPoolExecutor(8) as pool:
        given = list(pool.map(lambda one: one.send("POST", "/code", {}).status_code, several))
    assert set(given) == {200}
    assert len(codes(trip, parcel)) == 2


def test_three_in_an_hour_whoever_asks(trip, parcel, limits, buyer) -> None:
    for _ in range(3):
        done(buyer(parcel).send("POST", "/code", {}))
        trip.clock.advance(timedelta(minutes=3))
    opened = buyer(parcel)
    answer = opened.send("POST", "/code", {})
    assert refusal(answer) == (429, "asked_too_often")
    assert len(codes(trip, parcel)) == 4
    shown = state(opened)
    assert (shown["kind"], shown["times"], shown["per"]) == ("too_often", 3, "hour")
    wait = moment(shown["again_at"]) - trip.clock.now()
    assert timedelta(0) < wait <= timedelta(minutes=51)
    assert int(answer.headers["Retry-After"]) == pytest.approx(wait.total_seconds(), abs=2)
    trip.clock.advance(wait + timedelta(seconds=1))
    done(opened.send("POST", "/code", {}))


def test_six_in_a_day(trip, parcel, limits, buyer) -> None:
    opened, given = buyer(parcel), []
    for _ in range(8):
        given.append(opened.send("POST", "/code", {}).status_code)
        trip.clock.advance(timedelta(minutes=61))
    assert given == [200] * 6 + [429] * 2
    shown = state(opened)
    assert (shown["kind"], shown["times"], shown["per"]) == ("too_often", 6, "day")


def test_one_parcel_uses_up_nothing_of_another_or_of_staff(
    trip, post, parcel, limits, buyer
) -> None:
    for _ in range(3):
        done(buyer(parcel).send("POST", "/code", {}))
        trip.clock.advance(timedelta(minutes=3))
    another = trip.at_point(trip.book())
    done(buyer(another).send("POST", "/code", {}))
    support = trip.support()
    grants = done(support.get(f"/parcels/{parcel}/access-grants"))["items"]
    [handover] = [grant for grant in grants if grant["purpose"] == "handover"]
    body = {"reason": "not_received"}
    done(support.send("POST", f"/access-grants/{handover['id']}/resend", body))


def test_no_code_before_the_parcel_is_there(trip, post, limits, buyer) -> None:
    parcel = trip.book()
    opened = buyer(parcel)
    assert refusal(opened.send("POST", "/code", {})) == (409, "no_code_needed")
    assert state(opened)["kind"] == "not_yet"
    trip.at_hub(parcel)
    trip.rider.take(parcel, trip.hub_desk.holder)
    trip.rider.sync()
    trip.road.work()
    for _ in range(8):
        assert refusal(opened.send("POST", "/code", {})) == (409, "not_there_yet")
    assert state(opened)["kind"] == "not_yet"
    assert codes(trip, parcel) == []
    trip.shop.take(parcel, trip.rider.holder)
    trip.shop.sync()
    trip.road.work()
    trip.clock.advance(timedelta(minutes=3))
    done(opened.send("POST", "/code", {}))
    assert len(codes(trip, parcel)) == 2


def test_a_locked_code_stays_locked(trip, parcel, buyer) -> None:
    opened = buyer(parcel)
    right = codes(trip, parcel)[-1]
    for _ in range(5):
        trip.shop.enter(parcel, another_code(right))
    trip.shop.sync()
    trip.road.work()
    assert state(opened)["kind"] == "locked"
    assert done(opened.send("GET", "/parcel"))["is_code_locked"] is True
    assert refusal(opened.send("POST", "/code", {})) == (409, "code_locked")
    assert codes(trip, parcel) == [right]


def test_a_code_whose_time_is_over_is_followed_by_another(trip, parcel, buyer, query) -> None:
    opened = buyer(parcel)
    [[expires_at]] = query("SELECT expires_at FROM access_grant WHERE purpose = 'handover'")
    trip.clock.advance(expires_at - trip.clock.now() + timedelta(minutes=1))
    opened = buyer(parcel)
    assert state(opened)["kind"] == "ready"
    done(opened.send("POST", "/code", {}))
    old, new = codes(trip, parcel)
    assert old != new
    assert state(opened)["is_another"] is True


def test_what_goes_back_needs_no_code(trip, post, parcel, buyer) -> None:
    fields = {"parcel_id": parcel, "reason": "NOT_ORDERED"}
    trip.shop.device.record_unchecked("RECIPIENT_REFUSED", fields)
    trip.shop.sync()
    trip.road.work()
    post.arrive()
    opened = buyer(parcel)
    done(opened.send("POST", "/code", {}))
    trip.clock.advance(timedelta(minutes=61))
    trip.sign_staff_in()
    done(trip.ask_back(parcel))
    trip.road.work()
    assert state(opened)["kind"] == "not_needed"
    assert refusal(opened.send("POST", "/code", {})) == (409, "no_code_needed")


def test_an_sms_that_did_not_arrive_is_said(trip, post, parcel, buyer) -> None:
    opened = buyer(parcel)
    post.clear()
    done(opened.send("POST", "/code", {}))
    post.work()
    for provider in (post.one, post.two):
        [sent] = provider.taken
        post.report(provider, sent.reference, Failure.PHONE_OFF)
        post.work()
    shown = state(opened)
    assert (shown["kind"], shown["arrival"]) == ("sent", "failed")


def test_when_no_message_leaves_the_page_says_so_with_something_to_quote(
    trip, post, parcel, buyer
) -> None:
    opened = buyer(parcel)
    post.one.always = post.two.always = Refused(Failure.NO_CREDIT)
    done(opened.send("POST", "/code", {}))
    for _ in range(12):
        post.after(minutes=1)
        for job in post.jobs:
            post.run(job)
    shown = state(opened)
    assert shown["kind"] == "cannot_send"
    assert len(shown["reference"]) == 9


def test_the_code_is_in_no_answer_log_or_record(trip, post, parcel, buyer, query, caplog) -> None:
    caplog.set_level("DEBUG")
    opened = buyer(parcel)
    answers = [opened.send("POST", "/code", {}).text, opened.send("GET", "/code").text]
    code = codes(trip, parcel)[-1]
    kept = [
        query(f"SELECT row_to_json(t)::text FROM {table} t")  # noqa: S608
        for table in ("audit_entry", "idempotency_record", "outbox", "buyer_parcel", "message")
    ]
    logged = " ".join(str(vars(record)) for record in caplog.records)
    for text in (*answers, str(kept), logged):
        assert code not in text
        assert "712345678" not in text
    asked = "SELECT snapshot->>'reason' FROM audit_entry WHERE action = 'access_grant.resent'"
    assert query(asked) == [("asked_by_recipient",)]


def test_a_code_that_proves_a_phone_is_not_taken_for_the_one_to_collect(
    trip, post, parcel, buyer
) -> None:
    opened = buyer(parcel)
    post.clear()
    done(opened.send("POST", "/code", {}))
    post.work()
    post.arrive()
    trip.clock.advance(timedelta(minutes=1))
    context = RequestContext(Actor.system(), "a check", trip.clock)
    with trip.market.service.kernel.transactions.begin(context) as uow:
        tell_phone_check(uow, UUID(parcel), uuid4(), Wish.REFUSE)
    assert state(opened)["arrival"] == "arrived"
