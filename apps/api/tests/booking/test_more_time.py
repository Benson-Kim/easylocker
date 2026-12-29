"""A recipient who cannot come in time asks for more, and the shelf is not theirs for ever."""

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from threading import Barrier
from uuid import UUID, uuid4

import pytest
from devdb.identity import done
from devdb.post import Post

from app.features.parcels.commands.more_time import AskForMoreTime
from app.features.parcels.wiring import more_time
from app.partners import PARCEL_PARTNERS
from app.shared.errors import AppError
from app.shared.request_context import Actor, RequestContext

BUYER = "5678"
HOURS = "SELECT count(*) FROM audit_entry WHERE action = 'parcel.more_time_given'"


@pytest.fixture
def post(trip) -> Post:
    post = Post(trip.market.service, trip.road.inbox)
    trip.road._consumers = post.consumers
    trip.market.set("messages.support_phone", "0712 000 999")
    return post


class Asking:
    def __init__(self, trip) -> None:
        self.trip = trip

    def _with(self, work):
        context = RequestContext(Actor.anonymous(), uuid4().hex, self.trip.clock)
        with self.trip.market.service.kernel.transactions.begin(context) as uow:
            return work(more_time(uow, PARCEL_PARTNERS))

    def last_day(self, parcel) -> datetime:
        self.trip.sign_staff_in()
        shown = self.trip.road.parcel(parcel)["pickup_deadline"]
        return datetime.fromisoformat(shown.replace("Z", "+00:00"))

    def offer(self, parcel):
        return self._with(lambda asking: asking.offer(UUID(parcel)))

    def ask(self, parcel, last_day=None):
        seen = last_day or self.last_day(parcel)
        asked = AskForMoreTime(UUID(parcel), seen, "recipient_by_phone_menu")
        return self._with(lambda asking: asking.give(asked))

    def refused(self, parcel) -> str:
        """The same for the offer and for the request, and nothing moves."""
        before = self.last_day(parcel) if self.trip.road.parcel(parcel)["pickup_deadline"] else None
        codes = set()
        for work in (self.offer, lambda one: self.ask(one, before or self.trip.clock.now())):
            with pytest.raises(AppError) as refusal:
                work(parcel)
            codes.add(refusal.value.code)
        [code] = codes
        return code


@pytest.fixture
def asking(trip) -> Asking:
    return Asking(trip)


@pytest.fixture
def waiting(trip, post) -> str:
    parcel = trip.at_point(trip.book())
    post.arrive()
    post.clear()
    return parcel


def test_the_last_day_moves_as_the_offer_said_and_the_buyer_hears_it(
    trip, post, asking, waiting, query
) -> None:
    before, offer = asking.last_day(waiting), asking.offer(waiting)
    assert (offer.last_day, offer.times_left) == (before, 2)
    assert offer.new_last_day > before

    given = asking.ask(waiting)
    assert (given.last_day, given.is_new) == (offer.new_last_day, True)
    assert asking.last_day(waiting) == offer.new_last_day

    post.work()
    [text] = post.to(BUYER)
    local = offer.new_last_day + timedelta(hours=3)
    assert f": {local:%a} {local.day} {local:%b} {local:%H:%M}." in text
    assert "costs nothing" in text
    assert "If the shop sees another day, show this" in text
    [(facts,)] = query("SELECT snapshot FROM audit_entry WHERE action = 'parcel.more_time_given'")
    assert facts["asked_by"] == "recipient_by_phone_menu"


def test_one_press_twice_is_one_extension(trip, post, asking, waiting, query) -> None:
    seen = asking.last_day(waiting)
    first = asking.ask(waiting, seen)
    again = asking.ask(waiting, seen)
    assert (again.last_day, again.is_new) == (first.last_day, False)
    assert query(HOURS) == [(1,)]
    post.work()
    assert len(post.to(BUYER)) == 1


def test_five_presses_at_the_same_moment_are_one(asking, waiting, query) -> None:
    seen, together = asking.last_day(waiting), Barrier(5)

    def press(_):
        together.wait()
        return asking.ask(waiting, seen)

    with ThreadPoolExecutor(5) as pool:
        given = list(pool.map(press, range(5)))
    assert sorted(one.is_new for one in given) == [False] * 4 + [True]
    assert len({one.last_day for one in given}) == 1
    assert query(HOURS) == [(1,)]


def test_after_the_second_time_the_shelf_is_needed(asking, waiting) -> None:
    asking.ask(waiting)
    assert asking.offer(waiting).times_left == 1
    asking.ask(waiting)
    assert asking.refused(waiting) == "no_more_time"


def test_a_setting_stops_it_and_another_says_how_long(trip, asking, waiting) -> None:
    trip.market.set("pickup.more_time_hours", 1)
    offer = asking.offer(waiting)
    assert offer.new_last_day <= offer.last_day + timedelta(days=1)
    trip.market.set("pickup.more_time_times", 0)
    assert asking.refused(waiting) == "no_more_time"


def test_a_request_in_the_last_minutes_wins_when_it_comes_before_the_job(
    trip, asking, waiting
) -> None:
    trip.clock.advance(asking.last_day(waiting) - trip.clock.now() + timedelta(minutes=3))
    given = asking.ask(waiting)
    assert given.last_day > trip.clock.now()
    assert trip.expire() == 0
    assert trip.road.status(waiting) == "AT_POINT"


def test_a_request_after_the_job_is_told_that_it_goes_back(trip, asking, waiting) -> None:
    trip.clock.advance(asking.last_day(waiting) - trip.clock.now() + timedelta(minutes=3))
    trip.sign_staff_in()
    assert trip.expire() == 1
    assert asking.refused(waiting) == "goes_back"


def test_the_request_and_the_job_at_the_same_moment_agree(trip, asking, waiting) -> None:
    seen = asking.last_day(waiting)
    trip.clock.advance(seen - trip.clock.now() + timedelta(minutes=3))
    together = Barrier(2)

    def ask() -> str:
        together.wait()
        try:
            asking.ask(waiting, seen)
        except AppError as refused:
            return refused.code
        return "given"

    def end() -> int:
        together.wait()
        return trip.expire()

    with ThreadPoolExecutor(2) as pool:
        asked, ended = pool.submit(ask), pool.submit(end)
        outcome = asked.result(), ended.result()
    trip.sign_staff_in()
    assert outcome in {("given", 0), ("goes_back", 1)}
    expected = "AT_POINT" if outcome[0] == "given" else "EXPIRED"
    assert trip.road.status(waiting) == expected


def test_a_shop_without_network_that_knows_the_old_day_still_gives_it_out(
    trip, post, asking, waiting
) -> None:
    """The code on its phone says nothing about the last day."""
    old = asking.last_day(waiting)
    trip.shop.has_network = False
    asking.ask(waiting)
    post.work()
    trip.clock.advance(old - trip.clock.now() + timedelta(hours=1))
    assert trip.expire() == 0
    code = trip.road.inbox.codes(waiting, "handover")[-1]
    assert trip.shop.enter(waiting, code).outcome == "ACCEPTED"
    trip.shop.has_network = True
    assert trip.shop.sync()[-1] == ("APPLIED", None)
    trip.sign_staff_in()
    assert trip.road.status(waiting) == "DELIVERED"


def test_a_full_place_needs_the_room(trip, post, asking) -> None:
    trip.point = trip.market.place(area="Westlands", max_parcels=1)
    trip.shop = trip.road.desk(trip.point)
    parcel = trip.at_point(trip.book())
    assert asking.refused(parcel) == "place_is_full"


def test_a_place_that_closes_keeps_nothing_longer(trip, asking, waiting) -> None:
    trip.close(trip.point)
    assert asking.refused(waiting) == "place_is_closing"


def test_time_that_stands_still_needs_no_more(trip, asking, waiting) -> None:
    engineer = trip.market.service.join(trip.market.admin, "maintenance")
    version = done(engineer.get(f"/locations/{trip.point}"))["version"]
    done(engineer.send("POST", f"/locations/{trip.point}/report-fault", {"version": version}))
    assert asking.refused(waiting) == "time_stands_still"


def test_while_the_seller_has_not_answered_no_time_is_lost(trip, post, asking) -> None:
    trip.take_pay_on_delivery()
    parcel = trip.at_point(trip.book(pay_on_delivery="1500"))
    trip.paid_by_word(parcel, trip.shop)
    trip.clock.advance(timedelta(minutes=30))
    trip.chase()
    assert asking.refused(parcel) == "time_stands_still"
    done(trip.answer(parcel, "confirm"))
    assert asking.offer(parcel).times_left == 2


def test_a_refused_parcel_gets_none(trip, asking, waiting) -> None:
    trip.shop.device.record_unchecked(
        "RECIPIENT_REFUSED", {"parcel_id": waiting, "reason": "NOT_ORDERED"}
    )
    assert trip.shop.sync()[-1] == ("APPLIED", None)
    assert asking.refused(waiting) == "goes_back"


def test_a_parcel_that_is_not_there_yet_gets_none(trip, post, asking) -> None:
    assert asking.refused(trip.at_hub(trip.book())) == "not_waiting"


def test_nobody_promises_time_for_a_parcel_that_may_not_be_there(trip, post, asking, query) -> None:
    """Only the rider says that the shop has it."""
    parcel = trip.at_hub(trip.book())
    trip.rider.take(parcel, trip.hub_desk.holder)
    trip.rider.give(parcel, trip.shop.holder)
    trip.rider.sync()
    trip.clock.advance(timedelta(hours=25))
    trip.sign_staff_in()
    trip.road.run_job("custody.alert_unconfirmed")
    assert trip.road.status(parcel) == "AT_POINT"
    assert asking.refused(parcel) == "in_doubt"


def test_a_locked_code_moves_no_day_so_more_time_still_counts(trip, asking, waiting) -> None:
    for _ in range(6):
        trip.shop.enter(waiting, "000000")
    trip.shop.sync()
    trip.road.work()
    assert asking.ask(waiting).is_new


def test_nobody_is_told_of_time_they_no_longer_need(trip, post, asking, waiting, query) -> None:
    asking.ask(waiting)
    code = trip.road.inbox.codes(waiting, "handover")[-1]
    trip.shop.enter(waiting, code)
    trip.shop.sync()
    post.work()
    assert not [text for text in post.to(BUYER) if "new last day" in text]


def test_a_parcel_that_nobody_knows_gets_nothing(asking) -> None:
    with pytest.raises(AppError) as refusal:
        asking.offer(str(uuid4()))
    assert refusal.value.code == "not_found"
