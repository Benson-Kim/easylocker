"""What the recipient's page says about paying the seller, and "I have paid"."""

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta

import pytest
from devdb.identity import done, refusal
from devdb.post import Post
from devdb.road import pay_to

from app.features.buyers.domain.payment import when_to_pay

PATH, SAID = "/payment", "/payment/said-paid"
CLAIMS = "SELECT status, claims FROM cod_record"
TILL = {"kind": "TILL", "number": "55501", "ends_in": "01", "name": "Njeri Fabrics"}


@pytest.fixture
def post(trip) -> Post:
    post = Post(trip.market.service, trip.road.inbox)
    trip.road._consumers = post.consumers
    return post


@pytest.fixture
def payee(trip) -> None:
    body = {"version": 0, "kind": "TILL", "till": "55501", "registered_name": "Njeri Fabrics"}
    done(trip.seller.send("PUT", "/pay-on-delivery/till", body))


@pytest.fixture
def waiting(trip, post, payee) -> str:
    parcel = trip.at_point(trip.book(pay_on_delivery="1500.00"))
    post.arrive()
    post.clear()
    return parcel


def page(opened):
    return done(opened.send("GET", PATH))


def say(opened):
    return opened.send("POST", SAID, {})


def moment(text: str) -> datetime:
    return datetime.fromisoformat(text.replace("Z", "+00:00"))


def test_where_to_pay_is_shown_only_while_they_can_look_at_the_parcel(trip, payee, buyer) -> None:
    parcel = trip.book(pay_on_delivery="1500.00")
    opened = buyer(parcel)
    before = page(opened)
    assert (before["amount"], before["status"], before["when"]) == (
        "1500.00",
        "EXPECTED",
        "not_yet",
    )
    assert (before["pay_to"], before["may_say_paid"]) == (None, False)
    assert refusal(say(opened)) == (409, "not_to_be_paid_now")
    trip.at_hub(parcel)
    assert page(opened)["pay_to"] is None


def test_at_the_shop_it_names_the_till_and_the_name_to_compare(waiting, buyer) -> None:
    shown = page(buyer(waiting))
    assert (shown["when"], shown["pay_to"], shown["may_say_paid"]) == ("now", TILL, True)
    assert (shown["claim"], shown["answered_at"], shown["money_back"]) == (None, None, None)


def test_a_phone_number_that_takes_payments_is_not_shown_whole(trip, post, buyer) -> None:
    pochi = {
        "version": 0,
        "kind": "POCHI",
        "till": "0712 000 999",
        "registered_name": "Mama Njeri Shoes",
        "is_pochi": True,
    }
    done(trip.seller.send("PUT", "/pay-on-delivery/till", pochi))
    parcel = trip.at_point(trip.book(pay_on_delivery="1500.00"))
    answer = buyer(parcel).send("GET", PATH)
    shown = done(answer)["pay_to"]
    assert shown == {"kind": "POCHI", "number": None, "ends_in": "99", "name": "Mama Njeri Shoes"}
    assert "712000" not in answer.text


@pytest.mark.parametrize(
    ("status", "at_a_place", "more", "when"),
    [
        ("OUT_FOR_DELIVERY", False, {}, "now"),
        ("IN_TRANSIT", False, {}, "not_yet"),
        ("OUT_FOR_DELIVERY", True, {}, "not_yet"),
        ("AT_POINT", True, {}, "now"),
        ("AT_POINT", True, {"is_in_doubt": True}, "not_yet"),
        ("AT_POINT", True, {"goes_back": True}, "over"),
        ("EXPIRED", True, {}, "over"),
        ("DELIVERED", True, {}, "over"),
    ],
)
def test_it_is_paid_with_the_parcel_in_front_of_them(status, at_a_place, more, when) -> None:
    facts = {"goes_back": False, "is_in_doubt": False, **more}
    assert when_to_pay(status, at_a_place=at_a_place, **facts) == when


def test_saying_it_asks_the_seller_and_releases_nothing(trip, post, waiting, buyer, query) -> None:
    opened = buyer(waiting)
    now = trip.clock.now()
    assert done(say(opened)) == {"done": True}
    shown = page(opened)
    assert (shown["status"], shown["pay_to"], shown["may_say_paid"]) == (
        "CLAIMED_PAID",
        None,
        False,
    )
    claim = shown["claim"]
    assert moment(claim["at"]) == now
    waits = [moment(claim[one]) - now for one in ("remind_at", "wait_until", "support_asks_at")]
    assert waits == [timedelta(minutes=5), timedelta(minutes=15), timedelta(hours=24)]
    assert claim["seller_asked_at"] is None
    post.work()
    assert page(opened)["claim"]["seller_asked_at"] is not None
    assert trip.road.status(waiting) == "AT_POINT"
    [(facts,)] = query("SELECT snapshot FROM audit_entry WHERE action = 'pay_on_delivery.claimed'")
    assert facts["heard_by"] == "recipient_page"


def test_the_shop_and_the_seller_know_it_at_once(trip, post, waiting, buyer) -> None:
    done(say(buyer(waiting)))
    here = done(pay_to(trip.shop, waiting))
    assert (here["status"], here["payee"]) == ("CLAIMED_PAID", None)
    assert moment(here["said_paid_at"]) == trip.clock.now()
    post.work()
    assert any("says they paid KES 1,500" in message.text for message in post.taken)
    done(trip.answer(waiting, "dispute"))
    assert done(pay_to(trip.shop, waiting))["said_paid_at"] is None


def test_saying_it_twice_or_also_to_the_shop_is_once(trip, waiting, buyer, query) -> None:
    browsers = [buyer(waiting) for _ in range(3)]
    with ThreadPoolExecutor(3) as pool:
        assert [one.status_code for one in pool.map(say, browsers)] == [200] * 3
    trip.paid_by_word(waiting, trip.shop)
    assert query(CLAIMS) == [("CLAIMED_PAID", 1)]


@pytest.mark.parametrize("answer", ["confirm", "waive"])
def test_the_answer_of_the_seller_stands_on_the_page(trip, waiting, buyer, answer) -> None:
    opened = buyer(waiting)
    done(say(opened))
    more = {"reason": "OTHER", "note": "She is my sister"} if answer == "waive" else {}
    done(trip.answer(waiting, answer, **more))
    sent = opened.send("GET", PATH)
    shown = done(sent)
    assert shown["status"] == {"confirm": "CONFIRMED", "waive": "WAIVED"}[answer]
    assert moment(shown["answered_at"]) == trip.clock.now()
    assert (shown["claim"], shown["pay_to"], shown["may_say_paid"]) == (None, None, False)
    assert "sister" not in sent.text
    assert done(say(opened)) == {"done": True}
    assert page(opened)["status"] == shown["status"]


def test_when_the_seller_sees_no_money_it_can_be_said_twice_more(
    trip, waiting, buyer, query
) -> None:
    opened = buyer(waiting)
    for _ in range(3):
        assert page(opened)["may_say_paid"]
        done(say(opened))
        done(trip.answer(waiting, "dispute"))
    shown = page(opened)
    assert (shown["status"], shown["pay_to"], shown["may_say_paid"]) == ("DISPUTED", TILL, False)
    assert refusal(say(opened)) == (409, "said_often_enough")
    assert query(CLAIMS) == [("DISPUTED", 3)]


def test_the_wait_that_ended_is_said(trip, post, waiting, buyer) -> None:
    opened = buyer(waiting)
    done(say(opened))
    trip.clock.advance(timedelta(days=9))
    trip.chase()
    fresh = buyer(waiting)
    assert page(fresh)["claim"]["wait_ended_at"] is not None


def test_money_of_a_parcel_that_went_back_is_said_to_come_back(trip, payee, buyer) -> None:
    parcel = trip.at_hub(trip.book(pay_on_delivery="1500.00"))
    trip.close(trip.point)
    opened = buyer(parcel)
    done(trip.answer(parcel, "confirm"))
    assert page(opened)["money_back"] is None
    done(trip.ask_back(parcel, will_pay_back=True))
    assert page(opened)["when"] == "over"
    trip.back_from_hub(parcel)
    trip.chase()
    shown = page(opened)
    assert (shown["when"], shown["status"], shown["pay_to"]) == ("over", "CONFIRMED", None)
    assert moment(shown["money_back"]["since"]) == trip.clock.now()
    assert shown["money_back"]["said_repaid_at"] is None
    done(trip.answer(parcel, "repaid"))
    assert page(opened)["money_back"]["said_repaid_at"] is not None


def test_nothing_is_said_about_a_parcel_that_is_paid_already(trip, buyer) -> None:
    opened = buyer(trip.at_point(trip.book()))
    assert refusal(opened.send("GET", PATH)) == (409, "nothing_to_pay")
    assert refusal(say(opened)) == (409, "nothing_to_pay")


def test_the_digits_are_needed(trip, waiting, browser) -> None:
    token = done(trip.seller.send("POST", f"/parcels/{waiting}/buyer-links", {}))["link_token"]
    reader = browser()
    done(reader.open_link(token))
    assert refusal(reader.send("GET", PATH)) == (403, "digits_needed")
    assert refusal(say(reader)) == (403, "digits_needed")


def test_no_log_names_where_to_pay(waiting, buyer, caplog) -> None:
    caplog.set_level("DEBUG")
    opened = buyer(waiting)
    page(opened)
    done(say(opened))
    logged = " ".join(str(vars(record)) for record in caplog.records)
    assert "55501" not in logged
