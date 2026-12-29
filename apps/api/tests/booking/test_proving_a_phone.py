"""The code that shows that somebody holds the buyer's phone, before they decide about a parcel."""

import json
from datetime import timedelta
from uuid import UUID, uuid4

import pytest
from devdb.identity import done
from devdb.post import Post
from devdb.written import without_random

from app.features.messages.domain.failure import Failure
from app.features.messages.domain.kinds import Wish
from app.features.messages.domain.message import NoAnswer, Refused
from app.features.messages.ports import PhoneCheck
from app.features.messages.wiring import tell_phone_check
from app.shared.secret import Secret

BUYER = "5678"
PROOF = "730914"


class Checks:
    def __init__(self) -> None:
        self.open: dict[UUID, PhoneCheck] = {}

    def __call__(self, uow) -> "Checks":
        return self

    def live(self, check_id: UUID) -> PhoneCheck | None:
        return self.open.get(check_id)


@pytest.fixture
def checks() -> Checks:
    return Checks()


@pytest.fixture
def post(trip, checks) -> Post:
    post = Post(trip.market.service, trip.road.inbox, checks)
    trip.road._consumers = post.consumers
    return post


@pytest.fixture
def parcel(trip, post) -> str:
    parcel = trip.at_hub(trip.book())
    post.arrive()
    post.clear()
    trip.clock.advance(timedelta(minutes=1))
    return parcel


@pytest.fixture
def ask(trip, post, checks):
    def ask(parcel: str, wish: Wish = Wish.REFUSE, check: UUID | None = None) -> UUID:
        check = check or uuid4()
        until = trip.clock.now() + timedelta(minutes=10)
        checks.open.setdefault(check, PhoneCheck(Secret(PROOF), until))
        post._with(lambda uow, _: tell_phone_check(uow, UUID(parcel), check, wish))
        return check

    return ask


KEPT = "SELECT status, unsent, text FROM message WHERE kind = 'phone_check'"


def to_the_shop(trip, parcel) -> None:
    trip.clock.advance(timedelta(minutes=1))
    trip.rider.take(parcel, trip.hub_desk.holder)
    trip.rider.sync()
    trip.shop.take(parcel, trip.rider.holder)
    trip.shop.sync()
    trip.road.work()


def test_it_goes_to_the_buyer_once_and_its_code_is_nowhere_else(
    trip, post, parcel, ask, query, caplog
) -> None:
    caplog.set_level("DEBUG")
    check = ask(parcel, Wish.OTHER_COLLECTOR)
    ask(parcel, Wish.OTHER_COLLECTOR, check)
    post.work()
    [text] = post.to(BUYER)
    assert f"type {PROOF} on our page to let somebody else collect" in text
    assert "not the code to collect" in text
    assert query(KEPT) == [("accepted", None, None)]
    listed = json.dumps(post.rows(trip.support(), f"/parcels/{parcel}/messages"))
    assert "phone_check" in listed
    outbox = str(query("SELECT payload FROM outbox"))
    for place in (listed, outbox, caplog.text, str(query("SELECT fields FROM message"))):
        assert PROOF not in without_random(place)
    assert post.sent(parcel)[0] == "phone_check"


def test_a_second_provider_sends_the_same_one(post, parcel, ask) -> None:
    ask(parcel)
    post.one.script = [NoAnswer()]
    post.work()
    post.after(minutes=2)
    assert len(post.to(BUYER)) >= 2
    assert all(PROOF in text for text in post.to(BUYER))


def test_one_that_is_over_or_was_used_is_not_sent(post, parcel, checks, ask, query) -> None:
    post.one.always = post.two.always = Refused(Failure.UNREACHABLE)
    ask(parcel)
    used = ask(parcel)
    post.work()
    del checks.open[used]
    post.one.always = post.two.always = None
    post.after(minutes=10)
    assert post.to(BUYER) == []
    assert query(KEPT) == [("withdrawn", "not_needed", None)] * 2


def test_one_that_waited_names_the_minutes_that_are_left(post, parcel, ask) -> None:
    post.one.always = post.two.always = Refused(Failure.UNREACHABLE)
    ask(parcel)
    post.work()
    post.one.always = post.two.always = None
    post.after(minutes=4)
    [message] = [item for item in post.taken if item.to.endswith(BUYER)]
    assert PROOF in message.text
    assert "10 minutes" not in message.text


def test_one_that_fails_is_no_task_because_they_sit_at_the_page(
    trip, post, parcel, ask, query
) -> None:
    post.one.always = post.two.always = Refused(Failure.WRONG_NUMBER)
    ask(parcel)
    post.work()
    post.after(minutes=5)
    assert query(KEPT) == [("not_delivered", None, None)]
    assert done(trip.support().get("/custody-exceptions"))["items"] == []


def test_the_code_to_collect_is_still_the_first_one_after_it(trip, post, parcel, ask) -> None:
    ask(parcel, Wish.OTHER_PLACE)
    post.work()
    post.clear()
    to_the_shop(trip, parcel)
    [text] = post.to(BUYER)
    assert "is at" in text
    assert "new code" not in text


def test_when_nobody_asks_for_checks_none_is_sent(trip, parcel, query) -> None:
    post = Post(trip.market.service)
    post._with(lambda uow, _: tell_phone_check(uow, UUID(parcel), uuid4(), Wish.REFUSE))
    post.work()
    assert post.taken == []
    assert query(KEPT) == [("withdrawn", "not_needed", None)]
