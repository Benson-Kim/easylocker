"""The page asks for the whole number, so the first text that reaches a buyer has it."""

from datetime import timedelta
from uuid import UUID

import pytest
from devdb.identity import done
from devdb.post import Post

from app.features.messages.domain.failure import Failure
from app.features.messages.domain.kinds import Kind, Language
from app.features.messages.domain.message import Refused
from easylocker_rules import parse_tracking_number

BUYER = "5678"
NO_LINKS = "We never send payment links."


@pytest.fixture
def post(trip) -> Post:
    post = Post(trip.market.service, trip.road.inbox)
    trip.road._consumers = post.consumers
    return post


def digits(query, parcel: str) -> str:
    [(number,)] = query(f"SELECT tracking_number FROM parcel WHERE id = '{UUID(parcel)}'")  # noqa: S608
    return number


def whole(query, parcel: str) -> str:
    number = digits(query, parcel)
    return f"{number[:4]} {number[4:8]} {number[8:]}"


def to_the_shop(trip, parcel) -> None:
    trip.clock.advance(timedelta(minutes=1))
    trip.rider.take(parcel, trip.hub_desk.holder)
    trip.rider.sync()
    trip.shop.take(parcel, trip.rider.holder)
    trip.shop.sync()
    trip.road.work()


def refuse(post, because: Failure | None) -> None:
    for provider in (post.one, post.two):
        provider.always = Refused(because) if because else None


def test_the_first_text_has_it_and_so_has_the_code_after_it(trip, post, query) -> None:
    parcel = trip.at_hub(trip.book())
    [coming] = post.to(BUYER)
    assert whole(query, parcel) in coming
    assert NO_LINKS in coming

    post.clear()
    to_the_shop(trip, parcel)
    [code] = post.to(BUYER)
    assert whole(query, parcel) in code
    assert NO_LINKS not in code


def test_the_page_reads_the_number_as_the_text_writes_it(trip, post, query) -> None:
    parcel = trip.at_hub(trip.book())
    [coming] = post.to(BUYER)
    copied = coming.split("parcel ")[1].split(" for you")[0]
    assert parse_tracking_number(copied) == digits(query, parcel)


def test_goods_that_stay_sealed_are_announced_with_it(trip, post, query) -> None:
    body = trip.market.to_point(trip.seller, trip.point) | {"sealed_goods": "COSMETICS"}
    parcel = done(trip.seller.send("POST", "/parcels", body))["id"]
    post.work()
    [sealed] = post.to(BUYER)
    assert whole(query, parcel) in sealed
    assert NO_LINKS in sealed

    post.clear()
    trip.at_hub(parcel)
    [coming] = post.to(BUYER)
    assert whole(query, parcel) not in coming
    assert digits(query, parcel)[-5:] in coming


@pytest.mark.parametrize("because", [Failure.BLOCKED, Failure.WRONG_NUMBER])
def test_when_the_first_failed_the_next_makes_up_for_it(trip, post, query, because) -> None:
    refuse(post, because)
    parcel = trip.at_hub(trip.book())
    post.after(minutes=5)
    assert post.taken == []
    refuse(post, None)
    to_the_shop(trip, parcel)
    [text] = post.to(BUYER)
    assert whole(query, parcel) in text
    assert NO_LINKS in text


def test_a_first_text_that_was_reported_lost_does_not_count(trip, post, query) -> None:
    parcel = trip.at_hub(trip.book())
    for provider in (post.one, post.two):
        [sent] = [message for message in provider.taken if message.to.endswith(BUYER)]
        assert whole(query, parcel) in sent.text
        post.report(provider, sent.reference, Failure.NOT_SAID)
        post.work()
    post.clear()
    to_the_shop(trip, parcel)
    [text] = post.to(BUYER)
    assert whole(query, parcel) in text
    assert NO_LINKS in text


def test_the_next_text_says_what_the_first_had_no_room_for(trip, post, query) -> None:
    parcel = trip.at_hub(trip.book())
    [coming] = post.to(BUYER)
    assert NO_LINKS in coming
    query("UPDATE message SET fields = fields - 'warned' RETURNING id")
    post.clear()
    to_the_shop(trip, parcel)
    [text] = post.to(BUYER)
    assert NO_LINKS in text


def test_who_muted_the_first_text_gets_it_with_the_code(trip, post, query) -> None:
    earlier = trip.at_hub(trip.book())
    post.choose(earlier, Language.ENGLISH, Kind.COMING)
    post.clear()
    parcel = trip.at_hub(trip.book())
    assert post.to(BUYER) == []
    to_the_shop(trip, parcel)
    [text] = post.to(BUYER)
    assert whole(query, parcel) in text
    assert NO_LINKS in text


def test_a_payment_text_can_be_the_first(trip, post, query) -> None:
    trip.take_pay_on_delivery()
    refuse(post, Failure.BLOCKED)
    parcel = trip.at_hub(trip.book(pay_on_delivery="1500"))
    post.after(minutes=5)
    refuse(post, None)
    to_the_shop(trip, parcel)
    texts = post.to(BUYER)
    assert len(texts) == 2
    [priced] = [text for text in texts if "KES 1,500" in text]
    assert whole(query, parcel) in texts[0]
    assert digits(query, parcel)[-5:] in priced


def test_a_new_phone_gets_it_although_the_old_one_had_it(trip, post, query) -> None:
    parcel = trip.at_hub(trip.book())
    post.clear()
    trip.clock.advance(timedelta(minutes=1))
    post.correct_phone(parcel, "0799 040 111")
    to_the_shop(trip, parcel)
    [text] = post.to("0111")
    assert post.to(BUYER) == []
    assert whole(query, parcel) in text
    assert NO_LINKS in text


def test_the_whole_number_and_the_text_reach_no_log(trip, post, query, caplog) -> None:
    caplog.set_level("DEBUG")
    parcel = trip.at_hub(trip.book())
    to_the_shop(trip, parcel)
    post.after(minutes=2)
    post.arrive()
    assert len(post.to(BUYER)) >= 2
    number = digits(query, parcel)
    said = [record.getMessage() + repr(vars(record)) for record in caplog.records]
    kept = [str(row) for row in query("SELECT payload, subject_id FROM outbox")]
    for text in (*said, *kept, repr(post.taken)):
        for form in (number, whole(query, parcel), number[-5:]):
            assert form not in text
