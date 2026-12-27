"""A reservation runs out while the parcel is still booked."""

from datetime import timedelta
from uuid import UUID

import pytest
from devdb.identity import done, refusal
from devdb.post import Post

from app.features.capacity.wiring import RELEASE_EXPIRED
from app.features.parcels.consumers import parcel_consumers
from app.features.parcels.wiring import parcels, secure_place
from app.partners import PARCEL_PARTNERS
from app.shared.consumers import Consumers, Lane
from app.shared.errors import AppError
from app.shared.request_context import Actor, RequestContext
from worker.delivery import LaneWorker

CANCEL = {"version": 1, "reason": "OTHER"}


class Notices:
    def __init__(self) -> None:
        self.sent = []

    def place_lost(self, notice, *, event_id) -> None:
        self.sent.append(notice)


@pytest.fixture
def told(market):
    """Delivers what is waiting and returns what sellers were told."""
    notices = Notices()
    consumers = Consumers(parcel_consumers(PARCEL_PARTNERS, lambda uow: notices))

    def deliver() -> list:
        service = market.service
        worker = LaneWorker(
            service.kernel.transactions, consumers, service.clock, lane=Lane.MESSAGE
        )
        while worker.deliver_next():
            pass
        return notices.sent

    return deliver


def run_out(market) -> int:
    market.service.clock.advance(timedelta(hours=24))
    released: int = RELEASE_EXPIRED.run(market.service.kernel.transactions, market.service.clock)
    return released


def again(market, person):
    return market.service.sign_in_again(person)


def booked(market, seller, location) -> str:
    parcel: str = done(seller.send("POST", "/parcels", market.to_point(seller, location)))["id"]
    return parcel


def test_the_parcel_stays_booked_and_its_seller_is_told_once(market, told, query) -> None:
    location, seller = market.place(), market.seller()
    parcel = booked(market, seller, location)
    [(number,)] = query("SELECT tracking_number FROM parcel")

    assert run_out(market) == 1

    [notice] = told()
    assert (str(notice.seller_id), str(notice.parcel_id)) == (seller.organisation_id, parcel)
    assert notice.tracking_number == number
    assert query("SELECT status FROM parcel") == [("BOOKED",)]
    assert run_out(market) == 0
    assert len(told()) == 1


def test_a_seller_is_not_told_about_a_cancelled_parcel_or_a_place_taken_again(market, told) -> None:
    location, seller = market.place(), market.seller()
    kept, cancelled = (booked(market, seller, location) for _ in range(2))
    run_out(market)
    seller = again(market, seller)
    done(seller.send("POST", f"/parcels/{kept}/place"))
    done(seller.send("POST", f"/parcels/{cancelled}/cancel", CANCEL))

    assert told() == []


def test_the_seller_takes_the_place_again(market) -> None:
    location, seller = market.place(max_parcels=1), market.seller()
    parcel = booked(market, seller, location)
    run_out(market)
    seller = again(market, seller)

    kept = done(seller.send("POST", f"/parcels/{parcel}/place"))
    repeated = done(seller.send("POST", f"/parcels/{parcel}/place"))

    assert (kept["parcel_id"], kept["location_id"]) == (parcel, location)
    assert kept["kept_until"] == repeated["kept_until"]
    market.operations = again(market, market.operations)
    assert market.reserved(location) == 1


def test_a_full_or_closed_place_refuses_with_a_reason(market) -> None:
    location, seller = market.place(max_parcels=1), market.seller()
    parcel = booked(market, seller, location)
    run_out(market)
    seller, market.operations = again(market, seller), again(market, market.operations)
    newer = booked(market, seller, location)

    full = seller.send("POST", f"/parcels/{parcel}/place")
    assert refusal(full) == (409, "no_capacity")
    version = done(market.operations.get(f"/locations/{location}"))["version"]
    done(market.operations.send("POST", f"/locations/{location}/drain", {"version": version}))
    closed = seller.send("POST", f"/parcels/{parcel}/place")
    assert refusal(closed) == (409, "location_unavailable")
    assert done(seller.get(f"/parcels/{parcel}"))["status"] == "BOOKED"
    assert done(seller.get(f"/parcels/{newer}"))["status"] == "BOOKED"


def test_another_sellers_place_cannot_be_taken(market) -> None:
    seller, rival = market.seller(), market.seller("Duka la Pili")
    parcel = booked(market, seller, market.place())

    assert refusal(rival.send("POST", f"/parcels/{parcel}/place")) == (404, "not_found")


def test_whoever_takes_the_parcel_in_secures_its_place_first(market) -> None:
    location, seller = market.place(max_parcels=1), market.seller()
    parcel = UUID(booked(market, seller, location))
    run_out(market)
    context = RequestContext(Actor.system(), "drop-off", market.service.clock)

    def take_in():
        with market.service.kernel.transactions.begin(context) as uow:
            held = parcels(uow).get_for_custody(parcel)
            return secure_place(uow, PARCEL_PARTNERS).before_handover(held)

    assert take_in().location_id == location
    seller = again(market, seller)
    done(seller.send("POST", f"/parcels/{parcel}/cancel", CANCEL))
    with pytest.raises(AppError) as refused:
        take_in()
    assert refused.value.code == "not_possible_in_this_state"


@pytest.fixture
def post(market) -> Post:
    post = Post(market.service)
    post.work()
    post.clear()
    return post


def told_of_place(post) -> list[str]:
    post.work()
    return [message.text for message in post.taken if "place" in message.text]


def test_the_seller_really_gets_the_message_that_a_place_is_lost(market, post) -> None:
    seller, location = market.seller(), market.place(max_parcels=1)
    parcel = booked(market, seller, location)
    post.work()
    post.clear()
    assert run_out(market) == 1

    [text] = told_of_place(post)
    number = done(again(market, seller).get(f"/parcels/{parcel}"))["tracking_number"]
    assert number[-5:] in text
    assert "Choose a place again" in text


def test_a_place_lost_on_the_road_is_told_in_other_words(market, post, database) -> None:
    seller, location = market.seller(), market.place(max_parcels=1)
    booked(market, seller, location)
    run_out(market)
    with database.cluster.connect_admin(database.name) as connection:
        connection.execute(
            "UPDATE parcel SET status = 'IN_TRANSIT', holder_kind = 'RIDER',"
            " holder_id = gen_random_uuid()"
        )
    [text] = told_of_place(post)
    assert "is on its way, but Mama Njeri Shop has no free place" in text


def test_a_seller_whom_nobody_can_tell_becomes_a_task(market, post, database, query) -> None:
    seller, location = market.seller(), market.place(max_parcels=1)
    parcel = booked(market, seller, location)
    with database.cluster.connect_admin(database.name) as connection:
        connection.execute(
            "UPDATE organisation_member SET status = 'removed' WHERE organisation_id = %s",
            (seller.organisation_id,),
        )
    run_out(market)
    assert told_of_place(post) == []
    tasks = "SELECT parcel_id::text, kind, detail FROM custody_exception"
    assert query(tasks) == [(parcel, "message_not_delivered", "place_lost")]
