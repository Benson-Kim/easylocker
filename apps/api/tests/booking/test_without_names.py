"""A seller who ticks "Do not name the goods". Whoever sees the recipient's phone or finds the
label learns neither what it is nor who sent it, and the recipient still learns that it is no
trick, that something is to be paid, and how much."""

import re

import pytest
from devdb.identity import done
from devdb.post import Post
from devdb.road import pay_to

BUYER = "5678"
SELLER = "Mama Mboga"
GOODS = "2 lace sets"
PAYEE = "Mboga Fashions"
NAMES = re.compile(rf"{SELLER}|{GOODS}|{PAYEE}|55501|UNDERWEAR|underwear", re.IGNORECASE)


@pytest.fixture
def post(trip) -> Post:
    post = Post(trip.market.service, trip.road.inbox)
    trip.road._consumers = post.consumers
    body = {"version": 0, "kind": "TILL", "till": "55501", "registered_name": PAYEE}
    done(trip.seller.send("PUT", "/pay-on-delivery/till", body))
    return post


@pytest.fixture
def secret(trip, post) -> str:
    return trip.book(
        contents=GOODS, pay_on_delivery="1500.00", sealed_goods="UNDERWEAR", is_discreet=True
    )


@pytest.fixture
def holder(buyer, post):
    def new(parcel):
        opened = buyer(parcel)
        done(opened.send("POST", "/phone-checks", {"wish": "see"}))
        post.work()
        [code] = re.findall(r"type (\d{6}) on our page to see", post.to(BUYER)[-1])
        answer = opened.send("POST", "/phone-checks/answer", {"code": code})
        assert done(answer)["result"] == "matched"
        return opened

    return new


def test_no_message_names_the_seller_or_the_goods(trip, post, secret) -> None:
    trip.at_point(secret)
    post.arrive()
    post.work()
    texts = post.to(BUYER)
    assert len(texts) >= 3
    for text in texts:
        assert text.startswith("EasyLocker: ")
        assert "you ordered" in text
        assert not NAMES.search(text)
    assert any("Sealed until you pay" in text for text in texts)
    assert any("See on our page who sent it" in text for text in texts)
    assert any("KES 1,500 due" in text for text in texts)


def test_the_page_says_a_parcel_until_the_phone_was_checked(trip, secret, buyer, holder) -> None:
    trip.at_point(secret)
    sent = buyer(secret).send("GET", "/parcel")
    page = done(sent)
    assert not NAMES.search(sent.text)
    assert (page["seller"], page["contents"], page["sealed_goods"]) == (None, None, None)
    assert (page["names_withheld"], page["is_sealed"]) == (True, True)
    assert (page["money"]["amount"], page["money"]["state"]) == ("1500.00", "to_pay")
    assert page["place"]["name"]

    page = done(holder(secret).send("GET", "/parcel"))
    assert (page["seller"], page["contents"], page["sealed_goods"]) == (SELLER, GOODS, "UNDERWEAR")
    assert page["names_withheld"] is False


def test_what_is_to_be_paid_is_said_and_to_whom_with_the_phone(trip, secret, buyer, holder) -> None:
    trip.at_point(secret)
    sent = buyer(secret).send("GET", "/payment")
    page = done(sent)
    assert not NAMES.search(sent.text)
    assert (page["amount"], page["when"], page["may_say_paid"]) == ("1500.00", "now", True)
    assert (page["pay_to"], page["name_withheld"]) == (None, True)
    page = done(holder(secret).send("GET", "/payment"))
    assert (page["pay_to"]["name"], page["pay_to"]["number"]) == (PAYEE, "55501")
    assert page["name_withheld"] is False


def test_a_link_from_the_seller_opens_no_name(trip, secret, browser) -> None:
    token = done(trip.seller.send("POST", f"/parcels/{secret}/buyer-links", {}))["link_token"]
    reader = browser()
    opened = reader.open_link(token)
    for sent in (opened, reader.send("GET", "/parcel"), reader.send("GET", "/glimpse")):
        done(sent)
        assert not NAMES.search(sent.text)


def test_the_counter_names_the_payee_and_nothing_else(trip, secret) -> None:
    """Whoever pays compares that name with their own phone. Without it they could be cheated."""
    trip.at_point(secret)
    here = done(pay_to(trip.shop, secret))
    assert here["payee"]["registered_name"] == PAYEE
    assert "is_discreet" not in here
    assert GOODS not in str(here)


def test_the_seller_and_support_still_see_everything(trip, secret) -> None:
    trip.sign_staff_in()
    for person in (trip.seller, trip.support()):
        shown = done(person.get(f"/parcels/{secret}"))
        assert (shown["contents"], shown["is_discreet"]) == (GOODS, True)


def test_nobody_gets_it_who_did_not_ask(trip, post, buyer) -> None:
    parcel = trip.at_point(trip.book(contents=GOODS))
    post.arrive()
    post.work()
    assert all(text.startswith(SELLER) for text in post.to(BUYER))
    page = done(buyer(parcel).send("GET", "/parcel"))
    assert (page["seller"], page["contents"], page["names_withheld"]) == (SELLER, GOODS, False)
    assert done(trip.seller.get(f"/parcels/{parcel}"))["is_discreet"] is False
