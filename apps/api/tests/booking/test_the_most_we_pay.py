"""The most we pay for a lost parcel is known before it is booked, and never changes after."""

from datetime import timedelta
from decimal import Decimal

from devdb.identity import done, refusal

CAP = "liability.cap_amount"


def shown(trip, parcel):
    return done(trip.seller.get(f"/parcels/{parcel}"))["liability_cap"]


def kes(amount):
    return {"amount": amount, "currency": "KES"}


def test_a_seller_sees_the_limit_with_the_price_and_needs_no_settings_for_it(trip) -> None:
    assert trip.seller.get("/settings").status_code == 403
    assert trip.market.quote(trip.seller, location_id=trip.point)["liability_cap"] == kes("5000.00")


def test_the_limit_of_the_quote_holds_when_the_setting_changes_before_the_booking(trip) -> None:
    body = trip.market.to_point(trip.seller, trip.point)
    trip.clock.advance(timedelta(minutes=1))
    trip.market.set(CAP, "2000.00")

    receipt = done(trip.seller.send("POST", "/parcels", body))

    assert receipt["liability_cap"] == kes("5000.00")
    assert shown(trip, receipt["id"]) == kes("5000.00")
    later = trip.market.quote(trip.seller, location_id=trip.point)
    assert later["liability_cap"] == kes("2000.00")


def test_after_the_quote_ended_nobody_can_book_under_its_limit(trip) -> None:
    body = trip.market.to_point(trip.seller, trip.point)
    trip.market.set(CAP, "2000.00")
    trip.clock.advance(timedelta(hours=24))
    trip.seller = trip.market.service.sign_in_again(trip.seller)
    assert refusal(trip.seller.send("POST", "/parcels", body)) == (409, "quote_expired")


def test_a_later_change_never_touches_a_booked_parcel(trip) -> None:
    parcel = trip.book()
    trip.market.set(CAP, "1.00")
    trip.clock.advance(timedelta(days=1))
    trip.seller = trip.market.service.sign_in_again(trip.seller)
    assert shown(trip, parcel) == kes("5000.00")


def test_a_value_above_the_limit_is_booked_and_both_numbers_are_said(trip) -> None:
    trip.market.set(CAP, "1000.00")
    trip.clock.advance(timedelta(seconds=1))
    body = trip.market.to_point(trip.seller, trip.point, declared_value="3000.00")
    receipt = done(trip.seller.send("POST", "/parcels", body))
    assert Decimal(receipt["declared_value"]) == 3000
    assert receipt["liability_cap"] == kes("1000.00")


def test_a_parcel_from_before_says_that_there_is_no_limit_on_record(trip, query) -> None:
    parcel = trip.book()
    query("UPDATE parcel SET liability_cap = NULL RETURNING id")
    assert shown(trip, parcel) is None
    assert trip.road.status(trip.collected(parcel)) == "IN_TRANSIT"
