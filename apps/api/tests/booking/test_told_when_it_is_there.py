"""A buyer gets the code when there is something to collect. The shop can check it before that."""

from datetime import timedelta

from devdb.identity import done, refusal


def on_its_way(trip):
    """The last rider is about to bring it to the shop."""
    return trip.at_hub(trip.book())


def codes(trip, parcel):
    trip.road.work()
    return trip.road.inbox.codes(parcel, "handover")


def test_the_buyer_hears_when_it_arrives_and_not_before(trip) -> None:
    parcel = on_its_way(trip)
    trip.shop.fetch()
    assert [grant.parcel_id for grant in trip.shop.armed] == [parcel]
    assert codes(trip, parcel) == []

    trip.rider.take(parcel, trip.hub_desk.holder)
    trip.rider.sync()
    assert codes(trip, parcel) == []

    trip.shop.take(parcel, trip.rider.holder)
    trip.shop.sync()
    assert len(codes(trip, parcel)) == 1
    trip.road.work()
    assert len(codes(trip, parcel)) == 1


def test_the_code_the_shop_got_ahead_is_the_one_the_buyer_brings(trip) -> None:
    parcel = on_its_way(trip)
    trip.shop.fetch()
    trip.shop.has_network = False
    trip.shop.take(parcel, trip.rider.holder)
    trip.rider.take(parcel, trip.hub_desk.holder)
    trip.rider.give(parcel, trip.shop.holder)
    trip.rider.sync()

    [code] = codes(trip, parcel)
    assert trip.shop.enter(parcel, code).outcome == "ACCEPTED"


def test_nobody_can_have_it_sent_early(trip) -> None:
    parcel = on_its_way(trip)
    trip.road.work()
    support = trip.support()
    [grant] = [
        item
        for item in done(support.get(f"/parcels/{parcel}/access-grants"))["items"]
        if item["purpose"] == "handover" and item["status"] in ("issued", "pushed", "armed")
    ]
    path = f"/access-grants/{grant['id']}/resend"
    body = {"reason": "not_received"}
    assert refusal(support.send("POST", path, body)) == (409, "not_there_yet")


def test_a_code_that_was_replaced_on_the_road_is_sent_once_on_arrival(trip) -> None:
    parcel = on_its_way(trip)
    trip.shop.fetch()
    trip.road.revoke(trip.shop)
    trip.road.work()
    assert codes(trip, parcel) == []
    trip.shop = trip.road.second_desk(trip.point)
    trip.rider.take(parcel, trip.hub_desk.holder)
    trip.rider.sync()
    trip.shop.take(parcel, trip.rider.holder)
    trip.shop.sync()
    assert len(codes(trip, parcel)) == 1


def test_a_parcel_that_does_not_arrive_is_a_task_and_the_buyer_is_not_misled(trip, desk) -> None:
    parcel = on_its_way(trip)
    trip.rider.take(parcel, trip.hub_desk.holder)
    trip.rider.sync()
    trip.clock.advance(timedelta(hours=10))
    trip.sign_staff_in()
    trip.road.run_job("custody.watch_parcels")
    assert desk.found(parcel, "standing_still")
    assert codes(trip, parcel) == []


def test_a_buyer_at_a_door_still_hears_while_the_rider_is_coming(trip) -> None:
    parcel, desk = trip.at_hub(trip.book_to_door()), trip.road.desk(trip.last_hub)
    trip.rider.take(parcel, trip.hub_desk.holder)
    trip.rider.sync()
    desk.take(parcel, trip.rider.holder)
    desk.sync()
    assert len(codes(trip, parcel)) == 1
