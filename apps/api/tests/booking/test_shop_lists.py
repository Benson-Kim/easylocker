"""What a shop's people see of the parcels they have and wait for, and what they can say when one
cannot be found or something is wrong with it."""

import re
from datetime import timedelta
from uuid import UUID, uuid4

import pytest
from devdb.identity import done, refusal
from devdb.written import without_random

from app.features.buyers.adapters import SqlWhatTheySaid
from app.shared.rate_limits import LocalRateLimiter

APPLIED = ("APPLIED", None)
BUYER = "Achieng Otieno"


@pytest.fixture
def counter(trip, query):
    return Shop(trip, query)


class Shop:
    """The point at the end of the trip belongs to a shop of its own, with its own people."""

    def __init__(self, trip, query) -> None:
        self.trip = trip
        self.query = query
        self.keeper = self.host("Duka la Kona")
        trip.point = trip.market.place(area="Westlands", host_organisation_id=self.keeper_of)
        trip.shop = trip.road.desk(trip.point)

    def host(self, name):
        keeper = self.trip.market.seller(name)
        self.keeper_of = keeper.organisation_id
        self.query(
            f"WITH moved AS (UPDATE organisation SET kind = 'point_host'"  # noqa: S608
            f" WHERE id = '{keeper.organisation_id}' RETURNING id)"
            " UPDATE organisation_member SET organisation_kind = 'point_host',"
            " role_id = (SELECT id FROM role WHERE key = 'point_staff')"
            " WHERE organisation_id = (SELECT id FROM moved) RETURNING id"
        )
        return self.trip.market.service.sign_in_again(keeper)

    def list(self, place="HERE", person=None, at=None, **query):
        path = f"/locations/{at or self.trip.point}/parcels"
        more = "".join(f"&{name}={value}" for name, value in query.items())
        return (person or self.keeper).get(f"{path}?place={place}{more}")

    def items(self, place="HERE", **changes):
        return done(self.list(place, **changes))["items"]

    def shelve(self, parcel, shelf, person=None):
        path = f"/locations/{self.trip.point}/parcels/{parcel}/shelf"
        return (person or self.keeper).send("PUT", path, {"shelf": shelf})

    def report(self, parcel, what, words=None, person=None, key=None):
        body = {"parcel_id": parcel, "what": what, "words": words}
        path = f"/locations/{self.trip.point}/reports"
        return (person or self.keeper).send("POST", path, body, key=key)

    def found(self, parcel, person=None):
        path = f"/locations/{self.trip.point}/parcels/{parcel}/found"
        return (person or self.keeper).send("POST", path, {})

    def support(self):
        self.trip.sign_staff_in()
        return self.trip.support()

    def cases(self, parcel, person=None):
        path = f"/custody-exceptions?parcel_id={parcel}&status=open"
        return done((person or self.support()).get(path))["items"]


def test_a_shop_sees_a_first_name_and_the_last_day_and_nothing_that_is_not_its_business(
    counter,
) -> None:
    parcel = counter.trip.at_point(counter.trip.book())

    [item] = counter.items()

    shown = counter.trip.road.parcel(parcel)
    assert (item["parcel_id"], item["tracking_number"]) == (parcel, shown["tracking_number"])
    assert (item["first_name"], item["last_day"]) == ("Achieng", shown["pickup_deadline"])
    assert (item["place"], item["shelf"], item["goes_to"]) == ("HERE", None, None)
    assert (item["is_evidence"], item["is_sealed"], item["pay_on_delivery"]) == (False, False, None)
    for private in ("Otieno", "0712345678", "254712345678", "5678", "Leather", "3000"):
        assert private not in without_random(str(item))


def test_a_parcel_on_its_way_here_is_expected_and_then_is_here(counter) -> None:
    trip = counter.trip
    parcel = trip.at_hub(trip.book())
    assert [item["parcel_id"] for item in counter.items("EXPECTED")] == [parcel]
    assert counter.items() == []

    trip.rider.take(parcel, trip.hub_desk.holder)
    trip.rider.sync()
    trip.shop.take(parcel, trip.rider.holder)
    assert trip.shop.sync() == [APPLIED]

    assert counter.items("EXPECTED") == []
    assert [item["parcel_id"] for item in counter.items()] == [parcel]


def test_what_is_still_with_its_seller_or_goes_back_is_not_expected(counter) -> None:
    trip = counter.trip
    trip.book()
    going_back = trip.at_hub(trip.book())
    trip.close(trip.point)
    done(trip.ask_back(going_back))

    assert counter.items("EXPECTED") == []


def test_the_parcels_of_one_buyer_are_known_as_such_without_their_number(counter) -> None:
    trip = counter.trip
    phone = {"number": "0722000111", "confirmation": "0722000111"}
    other = {"recipient": {"name": "Achieng Atieno", "phone": phone}}
    first, second, third = trip.book(), trip.book(), trip.book(**other)
    for parcel in (first, second, third):
        trip.at_point(parcel)

    keys = {item["parcel_id"]: item["buyer_key"] for item in counter.items()}

    assert keys[first] == keys[second] != keys[third]


def test_a_payment_that_is_open_is_said_and_one_that_came_is_not(counter) -> None:
    trip = counter.trip
    trip.take_pay_on_delivery()
    parcel = trip.at_point(trip.book(pay_on_delivery="500"))
    [item] = counter.items()
    owed = {"amount": "500.00", "currency": "KES", "said_paid_at": None}
    assert item["pay_on_delivery"] == owed

    trip.paid_by_word(parcel, trip.shop)
    [item] = counter.items()
    assert item["pay_on_delivery"].pop("said_paid_at") is not None
    assert item["pay_on_delivery"] == {"amount": "500.00", "currency": "KES"}
    done(trip.answer(parcel, "confirm"))

    assert counter.items()[0]["pay_on_delivery"] is None


def test_a_parcel_passing_through_says_where_it_goes_and_who_takes_it(counter) -> None:
    trip = counter.trip
    parcel = trip.collected(trip.book_to_door())
    trip.shop.take(parcel, trip.rider.holder)
    assert trip.shop.sync() == [APPLIED]
    [item] = counter.items()
    assert item["goes_to"]["kind"] == "DOOR"
    assert item["last_day"] is None

    colleague = trip.road.rider()
    trip.road.assign(parcel, colleague)

    [item] = counter.items()
    assert item["leaves_with"]["rider"]["id"] == colleague.holder.id
    assert item["leaves_with"]["rider"]["first_name"] == "New"
    assert "Person" not in str(item)


def test_a_first_parcel_that_the_shop_looks_into_names_its_contents_before_it_is_sealed(
    counter,
) -> None:
    trip = counter.trip
    trip.market.set("sellers.staffed_first_parcels", 5, version=1)
    trip.book(drop_off_location_id=trip.point)

    [item] = counter.items("EXPECTED")
    assert item["contents"] == "Leather shoes"


def test_goods_that_are_not_to_be_named_are_named_only_to_the_shop_that_looks_into_them(
    counter,
) -> None:
    trip = counter.trip
    secret = {"contents": "2 lace sets", "sealed_goods": "UNDERWEAR", "is_discreet": True}
    trip.at_point(trip.book(**secret))
    [here] = counter.items()
    assert here["is_sealed"]
    assert not re.search("lace sets|underwear", str(here), re.IGNORECASE)

    trip.market.set("sellers.staffed_first_parcels", 5, version=1)
    trip.book(drop_off_location_id=trip.point, **secret)
    assert [item["contents"] for item in counter.items("EXPECTED")] == ["2 lace sets"]


def test_only_the_people_of_the_shop_see_its_list(counter) -> None:
    trip = counter.trip
    parcel = trip.at_point(trip.book())
    neighbour = counter.host("Duka la Pili")

    assert refusal(counter.list(person=neighbour)) == (404, "not_found")
    assert refusal(counter.shelve(parcel, "B2", neighbour)) == (404, "not_found")
    assert refusal(counter.report(parcel, "NOT_FOUND", person=neighbour)) == (404, "not_found")
    for person in (trip.seller, trip.rider.person, counter.support()):
        assert counter.list(person=person).status_code == 403
    assert len(counter.items(person=trip.market.operations)) == 1


def test_a_long_list_comes_in_pages(counter) -> None:
    trip = counter.trip
    booked = {trip.at_point(trip.book()) for _ in range(3)}

    first = done(counter.list(limit=2))
    rest = done(counter.list(limit=2, cursor=first["next_cursor"]))

    shown = [item["parcel_id"] for item in first["items"] + rest["items"]]
    assert (set(shown), len(shown), rest["next_cursor"]) == (booked, 3, None)


def test_the_other_phone_of_the_shop_finds_the_shelf(counter) -> None:
    trip = counter.trip
    parcel = trip.at_point(trip.book())
    done(counter.shelve(parcel, "B2"))
    done(counter.shelve(parcel, " C 1 "))
    assert counter.items()[0]["shelf"] == "C 1"

    done(counter.shelve(parcel, None))
    assert counter.items()[0]["shelf"] is None
    assert refusal(counter.shelve(parcel, "x" * 25))[0] == 422


def test_a_shelf_is_forgotten_when_the_parcel_has_left(counter) -> None:
    trip = counter.trip
    parcel = trip.collected(trip.book_to_door())
    trip.shop.take(parcel, trip.rider.holder)
    trip.shop.sync()
    done(counter.shelve(parcel, "B2"))
    trip.rider.take(parcel, trip.shop.holder)
    assert trip.rider.sync() == [APPLIED]
    assert refusal(counter.shelve(parcel, "B3")) == (404, "not_found")

    trip.shop.take(parcel, trip.rider.holder)
    trip.clock.advance(timedelta(minutes=1))
    trip.shop.sync()
    assert counter.items()[0]["shelf"] is None


def test_a_parcel_nobody_finds_is_a_case_with_a_number_and_its_last_day_waits(counter) -> None:
    trip = counter.trip
    parcel = trip.at_point(trip.book())
    said = done(counter.report(parcel, "NOT_FOUND", "Looked on every shelf"))
    trip.clock.advance(timedelta(minutes=1))
    again = done(counter.report(parcel, "NOT_FOUND"))
    assert said["number"] == again["number"]
    assert counter.items()[0]["search_number"] == said["number"]

    [case] = counter.cases(parcel)
    assert (case["kind"], case["detail"]) == ("not_found_at_shop", "NOT_FOUND")
    assert case["due_at"] is not None
    support = counter.support()
    found = done(support.get(f"/counter-reports?number={said['number'].replace(' ', '')}"))
    assert found["items"][-1]["words"] == "Looked on every shelf"
    assert found["items"][0]["exception_id"] == case["id"]

    trip.clock.advance(timedelta(days=30))
    trip.expire()
    trip.sign_staff_in()
    assert trip.road.status(parcel) == "AT_POINT"


def test_a_parcel_that_turns_up_ends_the_search_and_leaves_time_to_collect(counter) -> None:
    trip = counter.trip
    parcel = trip.at_point(trip.book())
    done(counter.report(parcel, "NOT_FOUND"))
    trip.clock.advance(timedelta(days=30))
    counter.keeper = trip.market.service.sign_in_again(counter.keeper)

    done(counter.found(parcel))
    done(counter.found(parcel))

    trip.expire()
    trip.sign_staff_in()
    shown = trip.road.parcel(parcel)
    assert shown["status"] == "AT_POINT"
    assert shown["pickup_deadline"] > (trip.clock.now() + timedelta(hours=23)).isoformat()
    assert counter.cases(parcel) == []
    assert counter.items()[0]["search_number"] is None


def test_a_search_ends_by_itself_when_the_parcel_was_handed_over(counter) -> None:
    trip = counter.trip
    parcel = trip.at_point(trip.book())
    done(counter.report(parcel, "NOT_FOUND"))
    trip.clock.advance(timedelta(minutes=5))
    trip.shop.enter(parcel, trip.road.code(parcel, "handover"))
    assert trip.shop.sync() == [APPLIED]
    trip.road.run_job("custody.watch_parcels")

    assert counter.cases(parcel) == []


@pytest.mark.parametrize("what", ["NOT_ORDERED", "EMPTY", "DAMAGED"])
def test_what_is_wrong_with_a_parcel_reaches_staff_also_after_it_was_handed_over(
    counter, what
) -> None:
    trip = counter.trip
    parcel = trip.at_point(trip.book())
    trip.shop.enter(parcel, trip.road.code(parcel, "handover"))
    assert trip.shop.sync() == [APPLIED]

    said = done(counter.report(parcel, what, "The buyer keeps it"))

    [case] = counter.cases(parcel)
    assert (case["kind"], case["detail"]) == ("shop_problem", what)
    support = counter.support()
    found = done(support.get(f"/counter-reports?exception_id={case['id']}"))["items"]
    assert [(one["number"], one["words"]) for one in found] == [
        (said["number"], "The buyer keeps it")
    ]
    body = {"version": case["version"], "ruling": "noted", "resolution": "Called both"}
    done(support.send("POST", f"/custody-exceptions/{case['id']}/resolve", body))
    assert done(counter.report(parcel, what))["number"] != said["number"]


def test_a_second_thing_that_is_wrong_is_added_to_the_same_case(counter) -> None:
    parcel = counter.trip.at_point(counter.trip.book())
    first = done(counter.report(parcel, "DAMAGED"))
    second = done(counter.report(parcel, "EMPTY", "Nothing in it"))
    assert first["number"] == second["number"]
    support = counter.support()
    said = done(support.get(f"/counter-reports?parcel_id={parcel}"))["items"]
    assert {one["what"] for one in said} == {"DAMAGED", "EMPTY"}


def test_a_shop_says_nothing_about_a_parcel_it_never_had(counter) -> None:
    trip = counter.trip
    elsewhere = trip.collected(trip.book_to_door())
    for what in ("NOT_FOUND", "EMPTY"):
        assert refusal(counter.report(elsewhere, what)) == (404, "not_found")
    expected = trip.at_hub(trip.book())
    assert refusal(counter.report(expected, "NOT_FOUND")) == (404, "not_found")
    assert refusal(counter.found(elsewhere)) == (404, "not_found")


def test_who_may_read_what_a_shop_said(counter) -> None:
    trip = counter.trip
    parcel = trip.at_point(trip.book())
    done(counter.report(parcel, "NOT_FOUND"))
    for person in (counter.keeper, trip.seller):
        assert person.get(f"/counter-reports?parcel_id={parcel}").status_code == 403


def test_our_staff_are_counted_by_the_buyers_on_a_list_and_a_shop_never_is(counter) -> None:
    trip = counter.trip
    for _ in range(3):
        parcel = trip.at_point(trip.book())
    done(counter.report(parcel, "NOT_FOUND"))
    trip.market.set("staff.looks_told_after", 20)
    trip.market.set("staff.looks_at_most", 50)
    support, operations = counter.support(), trip.market.operations
    trip.market.service.app.state.rate_limiter = LocalRateLimiter(trip.clock)

    assert {counter.list().status_code for _ in range(60)} == {200}
    for person, looks in ((operations, 48), (support, 50)):
        for _ in range(looks):
            person.get(f"/parcels/{uuid4()}")
    assert refusal(counter.list(person=operations)) == (429, "too_many_parcels")
    assert refusal(support.get("/counter-reports")) == (429, "too_many_parcels")

    trip.clock.advance(timedelta(hours=1))
    for _ in range(18):
        assert len(done(counter.list(person=operations))["items"]) == 3


class TestWhoCollects:
    """The buyer named somebody. Only the counter where it waits needs to know."""

    @pytest.fixture
    def named(self, counter, post):
        def name(parcel, who="Mary Wanjiku"):
            def said(uow, _):
                now = uow.context.now()
                kept = SqlWhatTheySaid(uow.session, now)
                known = kept.lock(UUID(parcel))
                known.collector_name, known.collector_at = who, now if who else None
                kept.save(known)

            post._with(said)

        return name

    def seen(self, counter, place="HERE", **changes):
        return [(item["collector"] or {}).get("name") for item in counter.items(place, **changes)]

    def test_the_shop_that_has_it_is_told(self, counter, named) -> None:
        trip = counter.trip
        parcel = trip.at_point(trip.book())
        assert self.seen(counter) == [None]
        named(parcel)
        assert self.seen(counter) == ["Mary Wanjiku"]
        named(parcel, "Grace Njeri Mwangi")
        assert self.seen(counter) == ["Grace Njeri Mwangi"]
        named(parcel, None)
        assert self.seen(counter) == [None]

    def test_nobody_is_told_before_it_is_there_or_after_it_has_left(self, counter, named) -> None:
        trip = counter.trip
        parcel = trip.at_hub(trip.book())
        named(parcel)
        assert self.seen(counter, "EXPECTED") == [None]
        trip.rider.take(parcel, trip.hub_desk.holder)
        trip.rider.sync()
        assert self.seen(counter, "EXPECTED") == [None]
        trip.shop.take(parcel, trip.rider.holder)
        trip.shop.sync()
        assert self.seen(counter) == ["Mary Wanjiku"]
        trip.rider.take(parcel, trip.shop.holder)
        trip.rider.sync()
        assert self.seen(counter) == []

    def test_another_shop_the_hub_the_rider_and_our_staff_never_are(self, counter, named) -> None:
        trip = counter.trip
        at_hub, waiting = trip.at_hub(trip.book()), trip.at_point(trip.book())
        for parcel in (at_hub, waiting):
            named(parcel)
        others = counter.host("Duka la Pili")
        assert counter.list(person=others).status_code == 404
        trip.sign_staff_in()
        operations = trip.market.operations
        assert self.seen(counter, person=operations) == [None]
        assert self.seen(counter, person=operations, at=trip.hub_desk.holder.id) == [None]
        rider = trip.market.service.join(trip.market.admin, "rider")
        assert counter.list(person=rider).status_code == 403
        for person in (operations, trip.support(), trip.seller, rider):
            for path in (f"/parcels/{waiting}", "/parcels", "/visits"):
                assert "Wanjiku" not in person.get(path).text

    def test_a_shop_on_the_way_to_another_one_is_not(self, counter, named) -> None:
        trip = counter.trip
        parcel = trip.at_hub(trip.book())
        named(parcel)
        first = counter.host("Duka la Pili")
        between = trip.market.place(area="Westlands", host_organisation_id=counter.keeper_of)
        desk = trip.road.desk(between)
        desk.take(parcel, trip.hub_desk.holder)
        desk.sync()
        assert self.seen(counter, person=first, at=between) == [None]
