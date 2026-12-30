"""A seller's first parcel, through HTTP, sign-in and the real features only."""

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier
from uuid import uuid4

import pytest
from devdb.identity import done, refusal
from devdb.places import rule

CBD, WESTLANDS = "Nairobi CBD", "Westlands"

CANCEL = {"version": 1, "reason": "OTHER"}


def test_a_seller_registers_is_approved_books_and_cancels(market, query) -> None:
    location = market.place(commission="20.00")
    seller = market.service.seller(market.admin)
    market.collect_from(seller)
    [waiting] = done(market.operations.get("/sellers"))["items"]
    assert (waiting["id"], waiting["status"]) == (seller.organisation_id, "pending")
    assert refusal(seller.send("POST", "/parcels", market.to_point(seller, location))) == (
        409,
        "seller_not_active",
    )
    approved = done(market.decide(seller, "approve", waiting["version"]))
    assert approved["status"] == "active"

    [offered] = done(seller.get("/destinations"))["items"]
    assert offered["id"] == location
    booking = market.to_point(seller, location)
    receipt = done(seller.send("POST", "/parcels", booking))

    assert receipt["price"]["total"] == "130.00"
    assert market.reserved(location) == 1
    assert query("SELECT parcel_id::text, kind FROM capacity_hold") == [(receipt["id"], "reserved")]
    [(lines, service, fee)] = query("SELECT price_breakdown, service, platform_fee FROM parcel")
    assert [line["label"] for line in lines] == ["collect", "point_handling", "platform_fee"]
    assert (service, str(fee)) == ("NEXT_DAY", "10.00")
    [listed] = done(seller.get("/parcels"))["items"]
    detail = done(seller.get(f"/parcels/{receipt['id']}"))
    assert listed["id"] == detail["id"] == receipt["id"]
    assert detail["destination"]["location"]["name"] == offered["name"]
    assert detail["price"]["total"] == "130.00"

    done(seller.send("POST", f"/parcels/{receipt['id']}/cancel", CANCEL))
    market.deliver_events()

    assert market.reserved(location) == 0
    assert query("SELECT released_at IS NOT NULL FROM capacity_hold") == [(True,)]


def test_another_sellers_parcel_does_not_exist(market) -> None:
    location = market.place()
    seller, rival = market.seller(), market.seller("Duka la Pili")
    parcel = done(seller.send("POST", "/parcels", market.to_point(seller, location)))["id"]

    assert refusal(rival.get(f"/parcels/{parcel}")) == (404, "not_found")
    assert refusal(rival.send("POST", f"/parcels/{parcel}/cancel", CANCEL)) == (404, "not_found")
    assert done(rival.get("/parcels"))["items"] == []


def test_a_full_place_refuses_and_leaves_nothing_behind(market, query) -> None:
    location = market.place(max_parcels=1)
    seller = market.seller()
    first, second = (market.to_point(seller, location) for _ in range(2))
    done(seller.send("POST", "/parcels", first))

    assert refusal(seller.send("POST", "/parcels", second)) == (409, "no_capacity")
    assert query("SELECT count(*) FROM parcel") == [(1,)]
    assert query("SELECT count(*) FROM capacity_hold") == [(1,)]
    assert done(seller.get("/destinations"))["items"] == []


def test_the_last_place_goes_to_one_of_two_sellers(market, query) -> None:
    location = market.place(max_parcels=1)
    sellers = [market.seller(), market.seller("Duka la Pili")]
    bookings = [(seller, market.to_point(seller, location)) for seller in sellers]
    together = Barrier(2)

    def book(sent) -> int:
        together.wait()
        return sent[0].send("POST", "/parcels", sent[1]).status_code

    with ThreadPoolExecutor(2) as pool:
        answers = Counter(pool.map(book, bookings))

    assert answers == {201: 1, 409: 1}
    assert query("SELECT count(*) FROM parcel") == [(1,)]


def test_a_draining_place_takes_no_new_parcel(market) -> None:
    location = market.place()
    seller = market.seller()
    done(seller.send("POST", "/parcels", market.to_point(seller, location)))
    late = market.to_point(seller, location)
    version = done(market.operations.get(f"/locations/{location}"))["version"]
    drained = market.operations.send("POST", f"/locations/{location}/drain", {"version": version})
    assert done(drained)["status"] == "draining"

    refused = seller.send("POST", "/parcels", late)

    assert refusal(refused) == (409, "location_unavailable")
    assert refused.json()["error"]["details"]["status"] == "DRAINING"


def test_a_changed_price_is_shown_and_can_be_confirmed(market) -> None:
    location = market.place()
    seller = market.seller()
    booking = market.to_point(seller, location)
    market.service.clock.advance(timedelta(minutes=1))
    market.publish(rule("collect", "120.00"), rule("return", "80.00"))

    refused = seller.send("POST", "/parcels", booking)

    assert refusal(refused) == (409, "price_changed")
    new = refused.json()["error"]["details"]
    assert (new["before"]["amount"], new["after"]["amount"]) == ("130.00", "150.00")
    again = {**booking, "quote_id": new["quote_id"], "option_id": new["option_id"]}
    assert done(seller.send("POST", "/parcels", again))["price"]["total"] == "150.00"


def test_an_old_or_invented_quote_is_refused(market) -> None:
    location = market.place()
    seller = market.seller()
    booking = market.to_point(seller, location)

    invented = {**booking, "option_id": "next-day"}
    assert refusal(seller.send("POST", "/parcels", invented)) == (404, "quote_not_found")
    market.service.clock.advance(timedelta(hours=1))
    assert refusal(seller.send("POST", "/parcels", booking)) == (409, "quote_expired")


def test_a_cheaper_quote_does_not_pay_for_another_place_or_a_heavier_parcel(market) -> None:
    near, far = market.place(), market.place(area=WESTLANDS)
    market.hub(CBD)
    seller = market.seller()
    cheap = market.to_point(seller, near)
    heavy = {**cheap["size"], "weight_g": cheap["size"]["weight_g"] + 1}
    elsewhere = {"kind": "POINT", "location_id": far}

    moved = seller.send("POST", "/parcels", {**cheap, "destination": elsewhere})
    grown = seller.send("POST", "/parcels", {**cheap, "size": heavy})

    assert refusal(moved) == (422, "destination_mismatch")
    assert refusal(grown) == (409, "parcel_does_not_fit")


def test_one_quote_books_one_parcel(market) -> None:
    location = market.place()
    seller = market.seller()
    booking = market.to_point(seller, location)
    done(seller.send("POST", "/parcels", booking))

    assert refusal(seller.send("POST", "/parcels", booking)) == (409, "quote_already_booked")
    assert market.reserved(location) == 1


def test_a_suspended_seller_cannot_book_and_their_parcels_go_on(market) -> None:
    location = market.place()
    seller = market.seller()
    parcel = done(seller.send("POST", "/parcels", market.to_point(seller, location)))["id"]
    waiting = market.to_point(seller, location)
    done(market.decide(seller, "suspend", 2))

    assert refusal(seller.send("POST", "/parcels", waiting)) == (409, "seller_not_active")
    assert done(seller.get(f"/parcels/{parcel}"))["status"] == "BOOKED"
    assert market.reserved(location) == 1
    done(market.decide(seller, "reinstate", 3))
    done(seller.send("POST", "/parcels", waiting))
    done(seller.send("POST", f"/parcels/{parcel}/cancel", CANCEL))


def legs(query) -> list[tuple]:
    return query(
        "SELECT kind, from_kind, to_kind, from_id::text, to_id::text,"
        " price::text FROM parcel_leg ORDER BY seq"
    )


def test_a_parcel_to_another_area_goes_through_the_hubs(market, query) -> None:
    first, last = market.hub(CBD), market.hub(WESTLANDS)
    seller = market.seller()
    address = market.address(seller, " westlands")
    quote = market.quote(seller, to_area=WESTLANDS)

    door = {"kind": "DOOR", "address_id": address}
    drop_off = market.place()
    sent = market.booking(quote, door, drop_off_location_id=drop_off)
    receipt = done(seller.send("POST", "/parcels", sent))

    assert receipt["price"]["total"] == "330.00"
    assert legs(query) == [
        ("COLLECT", "SELLER", "LOCATION", seller.organisation_id, first, "100.00"),
        ("LINE_HAUL", "LOCATION", "LOCATION", first, last, "70.00"),
        ("FINAL", "LOCATION", "ADDRESS", last, address, "150.00"),
    ]


def test_one_hub_for_both_areas_charges_no_haul_and_plans_none(market, query) -> None:
    market.hub(CBD)
    location = market.place(area=WESTLANDS)
    seller = market.seller()

    receipt = done(seller.send("POST", "/parcels", market.to_point(seller, location)))

    assert receipt["price"]["total"] == "130.00"
    assert legs(query) == [
        ("FINAL", "SELLER", "LOCATION", seller.organisation_id, location, "100.00")
    ]


def test_areas_without_a_route_are_not_offered(market) -> None:
    location = market.place(area=WESTLANDS)
    seller = market.seller()

    quote = market.quote(seller, location_id=location, to_area=WESTLANDS)

    assert quote["options"] == []
    assert {item["reason"] for item in quote["missing"]} == {"no_route"}


def test_a_route_that_closed_after_the_quote_is_refused(market) -> None:
    hub, location = market.hub(CBD), market.place(area=WESTLANDS)
    seller = market.seller()
    booking = market.to_point(seller, location)
    version = done(market.operations.get(f"/locations/{hub}"))["version"]
    done(market.operations.send("POST", f"/locations/{hub}/drain", {"version": version}))

    assert refusal(seller.send("POST", "/parcels", booking)) == (409, "no_route")


@pytest.mark.parametrize(
    ("area", "expected"),
    [(None, (409, "address_without_area")), (WESTLANDS, (422, "destination_mismatch"))],
)
def test_a_door_must_be_in_the_area_that_was_quoted(market, area, expected) -> None:
    seller = market.seller()
    address = market.address(seller, area)
    quote = market.quote(seller, to_area=CBD)

    door = {"kind": "DOOR", "address_id": address}

    assert refusal(seller.send("POST", "/parcels", market.booking(quote, door))) == expected


def test_a_desk_is_booked_as_a_point(market) -> None:
    location = market.place(kind="desk")
    seller = market.seller()

    receipt = done(seller.send("POST", "/parcels", market.to_point(seller, location)))

    assert receipt["destination_kind"] == "POINT"


def test_a_hub_is_no_destination(market) -> None:
    location = market.place()
    seller = market.seller()
    booking = market.to_point(seller, location)
    for unknown in (market.hub(CBD), str(uuid4())):
        booking["destination"]["location_id"] = unknown
        assert refusal(seller.send("POST", "/parcels", booking)) == (404, "location_not_found")
