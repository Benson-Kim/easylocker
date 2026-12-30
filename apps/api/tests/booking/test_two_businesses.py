"""One person with two businesses, and two windows."""

from uuid import uuid4

import pytest
from devdb.identity import done, refusal

TILL = "/pay-on-delivery/till"


class Windows:
    """Both share one sign-in. The first shows the shoes, the second has switched to the books."""

    def __init__(self, market):
        self.market = market
        self.person = market.seller("Shoes")
        self.shoes = self.person.organisation_id
        business = {"name": "Books", "legal_type": "business", "phone": self.person.phone}
        self.books = done(self.person.send("POST", "/organisations", business))["id"]
        self.person.act_for(self.books)
        done(market.decide(self.person, "approve", 1))
        market.collect_from(self.person)

    def send(self, method, path, body, shown=None, key=None):
        headers = {
            "Authorization": f"Bearer {self.person.token}",
            "Idempotency-Key": key or uuid4().hex,
        }
        if shown is not None:
            headers["X-Expected-Organisation"] = shown
        return self.market.service.client.request(method, path, json=body, headers=headers)

    def read(self, path, shown=None):
        headers = {"Authorization": f"Bearer {self.person.token}"}
        if shown is not None:
            headers["X-Expected-Organisation"] = shown
        return self.market.service.client.get(path, headers=headers)


@pytest.fixture
def windows(market) -> Windows:
    return Windows(market)


def tills(query):
    return dict(query("SELECT organisation_id::text, default_till FROM seller_profile"))


def test_a_window_that_shows_the_other_business_changes_nothing(windows, query) -> None:
    body, key = {"version": 0, "till": "55501"}, uuid4().hex

    refused = windows.send("PUT", TILL, body, shown=windows.shoes, key=key)
    assert refusal(refused) == (409, "organisation_changed")
    assert tills(query) == {}

    windows.person.act_for(windows.shoes)
    done(windows.send("PUT", TILL, body, shown=windows.shoes, key=key))
    assert tills(query) == {windows.shoes: "55501"}


def test_it_holds_for_booking_too(windows, query) -> None:
    location = windows.market.place()
    body = windows.market.to_point(windows.person, location)
    refused = windows.send("POST", "/parcels", body, shown=windows.shoes)
    assert refusal(refused) == (409, "organisation_changed")
    assert query("SELECT count(*) FROM parcel") == [(0,)]
    done(windows.send("POST", "/parcels", body, shown=windows.books))


def test_an_older_page_that_says_nothing_still_works(windows, query) -> None:
    done(windows.send("PUT", TILL, {"version": 0, "till": "55501"}))
    assert tills(query) == {windows.books: "55501"}


def test_what_is_no_id_is_refused(windows, query) -> None:
    sent = windows.send("PUT", TILL, {"version": 0, "till": "55501"}, shown="shoes")
    assert refusal(sent) == (422, "validation_failed")
    assert tills(query) == {}


def test_the_way_back_is_never_refused(windows) -> None:
    choice = {"organisation_id": windows.shoes}
    done(windows.send("PUT", "/session/organisation", choice, shown=windows.shoes))


def test_a_page_never_gets_the_rows_of_the_other_business(windows) -> None:
    done(windows.send("PUT", TILL, {"version": 0, "till": "55501"}))
    for path in (TILL, "/parcels", "/recipients", f"/organisations/{windows.books}"):
        refused = windows.read(path, windows.shoes)
        assert refusal(refused) == (409, "organisation_changed"), path
        assert windows.read(path, windows.books).status_code == 200, path
        assert windows.read(path).status_code == 200, path
    assert refusal(windows.read(TILL, "shoes")) == (422, "validation_failed")


def test_where_the_person_stands_can_always_be_read(windows) -> None:
    session = done(windows.read("/session", windows.shoes))
    assert session["active_organisation_id"] == windows.books
    assert windows.read("/areas", windows.shoes).status_code == 200


def test_a_person_without_an_organisation_is_not_taken_for_one_with(market) -> None:
    person = market.seller()
    fresh = market.service.sign_in(person.phone)
    headers = {
        "Authorization": f"Bearer {fresh.token}",
        "Idempotency-Key": uuid4().hex,
        "X-Expected-Organisation": str(uuid4()),
    }
    body = {"version": 0, "till": "55501"}
    sent = market.service.client.request("PUT", TILL, json=body, headers=headers)
    assert refusal(sent) == (409, "organisation_changed")
