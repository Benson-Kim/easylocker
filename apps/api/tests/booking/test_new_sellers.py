"""What a seller may do before we know them well."""

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier

import pytest
from devdb.identity import done, refusal

CBD, WESTLANDS = "Nairobi CBD", "Westlands"
PER_DAY, HIGHEST = "sellers.parcels_per_day", "sellers.max_declared_value"
FIRST = "sellers.staffed_first_parcels"


def details(response):
    return response.json()["error"]["details"]


def book(market, seller, location, **changes):
    return seller.send("POST", "/parcels", market.to_point(seller, location, **changes))


def limits(market, seller):
    return done(market.operations.get(f"/seller-limits/{seller.organisation_id}"))


def raise_limits(market, seller, version=0, per_day=50, highest="10000.00", by=None):
    body = {
        "version": version,
        "parcels_per_day": per_day,
        "max_declared_value": highest,
        "reason": "Known business, checked by phone",
    }
    path = f"/seller-limits/{seller.organisation_id}"
    return (by or market.operations).send("PUT", path, body)


def test_the_eleventh_parcel_of_a_day_is_refused_and_the_next_day_starts_again(market) -> None:
    location, seller = market.place(max_parcels=20), market.seller()
    parcels = [done(book(market, seller, location)) for _ in range(10)]

    refused = book(market, seller, location)

    assert refusal(refused) == (409, "daily_parcel_limit")
    told = details(refused)
    assert (told["limit"], told["booked"]) == (10, 10)
    assert told["resets_at"] == "2030-01-16T00:00:00+03:00"
    done(
        seller.send(
            "POST", f"/parcels/{parcels[0]['id']}/cancel", {"version": 1, "reason": "OTHER"}
        )
    )
    done(book(market, seller, location))
    assert refusal(book(market, seller, location)) == (409, "daily_parcel_limit")


def test_the_day_ends_at_midnight_in_nairobi(market) -> None:
    location, seller = market.place(), market.seller()
    market.set(PER_DAY, 1)
    clock = market.service.clock
    done(book(market, seller, location))
    midnight = clock.now().replace(hour=21, minute=0, second=0, microsecond=0)

    clock.advance(midnight - clock.now() - timedelta(seconds=1))
    seller = market.service.sign_in(seller.phone).act_for(seller.organisation_id)
    assert refusal(book(market, seller, location)) == (409, "daily_parcel_limit")
    clock.advance(timedelta(seconds=1))
    done(book(market, seller, location))


def test_bookings_at_the_same_moment_cannot_pass_the_daily_limit(market, query) -> None:
    location, seller = market.place(max_parcels=20), market.seller()
    market.set(PER_DAY, 3, organisation_id=seller.organisation_id)
    bookings = [market.to_point(seller, location) for _ in range(6)]
    together = Barrier(len(bookings))

    def send(body) -> str:
        together.wait()
        answer = seller.send("POST", "/parcels", body)
        return "booked" if answer.is_success else refusal(answer)[1]

    with ThreadPoolExecutor(len(bookings)) as pool:
        answers = Counter(pool.map(send, bookings))

    assert answers == {"booked": 3, "daily_parcel_limit": 3}
    assert query("SELECT count(*) FROM parcel") == [(3,)]
    assert market.reserved(location) == 3


def test_a_parcel_worth_more_than_the_limit_is_refused(market) -> None:
    location, seller = market.place(), market.seller()

    dear = book(market, seller, location, declared_value="10000.01")
    silent = book(market, seller, location, declared_value=None)

    assert refusal(dear) == (409, "declared_value_too_high")
    assert details(dear) == {"maximum": {"amount": "10000.00", "currency": "KES"}}
    assert refusal(silent) == (422, "declared_value_needed")
    done(book(market, seller, location, declared_value="10000.00"))


def test_raising_one_sellers_limits_is_audited_and_changes_nobody_else(market, query) -> None:
    location, seller, other = market.place(), market.seller(), market.seller("Duka la Pili")
    before = limits(market, seller)
    assert (before["version"], before["parcels_per_day"]) == (0, 10)
    assert before["may_be_raised"] is False

    alone = raise_limits(market, seller, highest="50000.00")
    assert refusal(alone) == (409, "second_person_needed")
    assert limits(market, seller) | {"as_of": 0} == before | {"as_of": 0}
    scope = {"organisation_id": seller.organisation_id}
    market.set("sellers.max_declared_value", "50000.00", **scope)

    raised = done(raise_limits(market, seller, version=1, highest="50000.00"))

    assert (raised["parcels_per_day"], raised["max_declared_value"]) == (50, "50000.00")
    assert raised["version"] == 2
    done(book(market, seller, location, declared_value="45000.00"))
    assert refusal(book(market, other, location, declared_value="45000.00")) == (
        409,
        "declared_value_too_high",
    )
    person = market.operations.session()["person"]["id"]
    [(actor, facts)] = query(
        "SELECT actor_id::text, snapshot FROM audit_entry WHERE action = 'seller_limits.changed'"
    )
    assert actor == person
    assert (facts["parcels_per_day"], facts["had_earned_it"]) == (50, False)
    reasons = query("SELECT reason FROM setting WHERE name = 'sellers.parcels_per_day'")
    assert reasons == [("Known business, checked by phone",)]


def test_a_stale_change_of_limits_returns_409(market) -> None:
    seller = market.seller()
    done(raise_limits(market, seller))

    stale = raise_limits(market, seller, per_day=5)

    assert stale.status_code == 409
    assert stale.json()["error"]["clash"]["values"]["parcels_per_day"] == 50
    assert limits(market, seller)["parcels_per_day"] == 50


def test_sellers_cannot_see_or_raise_their_limits(market) -> None:
    seller = market.seller()

    assert raise_limits(market, seller, by=seller).status_code == 403
    assert seller.get(f"/seller-limits/{seller.organisation_id}").status_code == 403
    nobody = market.operations.organisation_id
    assert market.operations.get(f"/seller-limits/{nobody}").status_code == 404


def test_thirty_days_and_thirty_deliveries_make_a_seller_eligible(market, database) -> None:
    location, seller = market.place(max_parcels=40), market.seller()
    market.set(PER_DAY, 30)
    for _ in range(30):
        done(book(market, seller, location))
    with database.cluster.connect_admin(database.name) as connection:
        connection.execute(
            "UPDATE parcel SET status = 'DELIVERED', holder_kind = 'RECIPIENT', holder_id = id,"
            " delivered_at = created_at, delivered_by_device_id = gen_random_uuid(),"
            " delivered_from_kind = 'LOCATION', delivered_from_id = destination_location_id,"
            " delivered_from_status = 'AT_POINT'"
        )
    assert limits(market, seller)["delivered_parcels"] == 30
    assert limits(market, seller)["may_be_raised"] is False

    market.service.clock.advance(timedelta(days=30))
    market.operations = market.service.sign_in_again(market.operations)

    shown = limits(market, seller)
    assert (shown["may_be_raised"], shown["parcels_per_day"]) == (True, 30)


def to_a_door(market, seller, **changes):
    door = {"kind": "DOOR", "address_id": market.address(seller, CBD)}
    return market.booking(market.quote(seller, to_area=CBD), door, **changes)


def test_the_first_parcels_pass_a_staffed_point_and_show_their_contents(market) -> None:
    point, locker = market.place(), market.place(kind="locker")
    seller = market.seller()

    refused = seller.send("POST", "/parcels", to_a_door(market, seller))

    assert refusal(refused) == (409, "staffed_point_needed")
    assert details(refused) == {"first_parcels": 3, "handed_over": 0}
    wrong = to_a_door(market, seller, drop_off_location_id=locker)
    assert refusal(seller.send("POST", "/parcels", wrong)) == (404, "drop_off_not_found")
    sent = to_a_door(market, seller, drop_off_location_id=point)
    parcel = done(seller.send("POST", "/parcels", sent))
    shown = done(seller.get(f"/parcels/{parcel['id']}"))
    assert (shown["contents_check_required"], shown["drop_off_location_id"]) == (True, point)
    assert done(book(market, seller, point))["contents_check_required"] is True


def test_booking_and_cancelling_does_not_use_up_the_first_parcels(market) -> None:
    point, seller = market.place(), market.seller()
    for _ in range(3):
        parcel = done(book(market, seller, point))["id"]
        cancel = {"version": 1, "reason": "OTHER"}
        done(seller.send("POST", f"/parcels/{parcel}/cancel", cancel))

    refused = seller.send("POST", "/parcels", to_a_door(market, seller))

    assert refusal(refused) == (409, "staffed_point_needed")


def test_after_three_parcels_any_route_is_open(market) -> None:
    seller = market.seller()
    market.hand_over(seller, 3)

    parcel = done(seller.send("POST", "/parcels", to_a_door(market, seller)))

    assert parcel["contents_check_required"] is False


def test_the_first_parcels_rule_can_be_switched_off(market) -> None:
    seller = market.seller()
    market.set(FIRST, 0)

    parcel = done(seller.send("POST", "/parcels", to_a_door(market, seller)))

    assert parcel["contents_check_required"] is False


@pytest.mark.parametrize(
    ("contains", "version", "code"),
    [
        (["CASH"], 2, "contents_refused"),
        (["LOOSE_BATTERIES"], 2, "contents_refused"),
        ([], 1, "refused_goods_list_changed"),
        ([], 3, "refused_goods_list_changed"),
    ],
)
def test_refused_goods_are_not_booked(market, query, contains, version, code) -> None:
    location, seller = market.place(), market.seller()
    answer = {"list_version": version, "contains": contains}

    assert refusal(book(market, seller, location, refused_goods=answer)) == (409, code)
    assert query("SELECT count(*) FROM parcel") == [(0,)]


def test_a_parcel_records_the_list_its_seller_answered(market) -> None:
    location, seller = market.place(), market.seller()
    offered = done(seller.get("/refused-goods"))
    assert offered["list_version"] == 2
    assert set(offered["categories"]) > {"CASH", "PERISHABLES", "WEAPONS", "LIVE_ANIMALS"}

    parcel = done(book(market, seller, location))["id"]

    shown = done(seller.get(f"/parcels/{parcel}"))
    assert shown["refused_goods_version"] == offered["list_version"]


def test_a_quote_from_another_area_is_refused(market) -> None:
    location, seller = market.place(), market.seller()
    booking = market.to_point(seller, location)
    moved = market.collect_from(seller, WESTLANDS, version=1)
    assert (moved["version"], moved["address"]["area"]) == (2, WESTLANDS)

    refused = seller.send("POST", "/parcels", booking)

    assert refusal(refused) == (409, "pickup_area_mismatch")
    assert details(refused) == {"quoted_area": CBD, "collection_area": WESTLANDS}


def test_a_seller_says_where_parcels_are_collected_before_booking(market) -> None:
    location = market.place()
    seller = market.service.seller(market.admin)
    done(market.decide(seller, "approve", 1))
    assert seller.get("/collection-address").status_code == 404
    assert refusal(book(market, seller, location)) == (409, "collection_address_needed")
    market.collect_from(seller)

    parcel = done(book(market, seller, location))["id"]

    assert done(seller.get(f"/parcels/{parcel}"))["pickup_area"] == CBD


def test_a_collection_address_is_the_sellers_own_versioned_and_known(market) -> None:
    seller, rival = market.seller(), market.seller("Duka la Pili")

    def put(address, version=1):
        body = {"version": version, "address_id": address}
        return seller.send("PUT", "/collection-address", body)

    assert refusal(put(market.address(rival, CBD))) == (404, "address_not_found")
    assert refusal(put(market.address(seller, "Atlantis"))) == (422, "unknown_area")
    assert refusal(put(market.address(seller, None))) == (409, "address_without_area")
    assert put(market.address(seller, WESTLANDS), version=0).status_code == 409
    assert done(seller.get("/collection-address"))["address"]["area"] == CBD


def test_the_booking_rate_is_a_setting_for_one_seller(market) -> None:
    location, seller = market.place(), market.seller()
    market.set("bookings.per_person_per_minute", 1, organisation_id=seller.organisation_id)
    throttled = market.with_real_limits()

    assert throttled(seller, market.to_point(seller, location)) == 201
    assert throttled(seller, market.to_point(seller, location)) == 429
