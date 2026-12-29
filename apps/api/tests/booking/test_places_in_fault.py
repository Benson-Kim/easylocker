"""A place that cannot be relied on: nobody loses time by it, and people hear of it."""

from datetime import datetime, timedelta
from uuid import UUID

import pytest
from devdb.identity import done

from app.features.locations.wiring import location_commands
from app.features.parcels.consumers import recipient_consumers
from app.features.parcels.wiring import parcel_jobs
from app.partners import PARCEL_PARTNERS
from app.shared.consumers import Consumers, Lane
from app.shared.jobs import job_context
from worker.delivery import LaneWorker


class Place:
    """The point where the parcels of a trip wait."""

    def __init__(self, trip):
        self.trip, self.sent = trip, []
        self.engineer = trip.market.service.join(trip.market.admin, "maintenance")

    def place_news(self, news, *, message_id, timeout):
        self.sent.append(news)

    def step(self, name):
        staff = self.engineer
        version = done(staff.get(f"/locations/{self.trip.point}"))["version"]
        done(staff.send("POST", f"/locations/{self.trip.point}/{name}", {"version": version}))

    def command(self, name):
        kernel = self.trip.market.service.kernel
        with kernel.transactions.begin(job_context(self.trip.clock)) as uow:
            getattr(location_commands(uow), name)(UUID(self.trip.point))

    def after(self, **time):
        self.trip.clock.advance(timedelta(**time))
        self.engineer = self.trip.market.service.sign_in_again(self.engineer)
        self.trip.sign_staff_in()

    def deliver(self):
        transactions = self.trip.market.service.kernel.transactions
        consumers = Consumers(recipient_consumers(PARCEL_PARTNERS, lambda: self))
        for lane in (Lane.DEFAULT, Lane.MESSAGE):
            worker = LaneWorker(transactions, consumers, self.trip.clock, lane=lane)
            while worker.deliver_next():
                pass
        news, self.sent = self.sent, []
        return news

    def expire(self):
        job = parcel_jobs(PARCEL_PARTNERS)[0]
        return job.run(self.trip.market.service.kernel.transactions, self.trip.clock)

    def deadline(self, parcel):
        return datetime.fromisoformat(
            self.trip.road.parcel(parcel)["pickup_deadline"].replace("Z", "+00:00")
        )


@pytest.fixture
def place(trip) -> Place:
    return Place(trip)


def test_a_fault_costs_the_recipient_no_time(trip, place) -> None:
    parcel = trip.at_point(trip.book())
    before = place.deadline(parcel)
    place.step("report-fault")
    [still] = place.deliver()
    assert (str(still.parcel_id), still.collect_by) == (parcel, None)

    place.after(days=10)
    assert place.expire() == 0
    place.step("clear-fault")
    assert place.expire() == 0, "the time was not given back yet"

    [back] = place.deliver()
    after = place.deadline(parcel)
    assert timedelta(days=10) <= after - before < timedelta(days=10, minutes=1)
    assert back.collect_by == after
    assert trip.road.parcel(parcel)["status"] == "AT_POINT"

    place.trip.clock.advance(after - trip.clock.now() + timedelta(seconds=1))
    assert place.expire() == 1


def test_the_time_is_given_back_once(trip, place, query) -> None:
    parcel = trip.at_point(trip.book())
    place.step("report-fault")
    place.after(days=1)
    place.step("clear-fault")
    place.deliver()
    first = place.deadline(parcel)
    query(
        "UPDATE outbox SET done_at = NULL"
        " WHERE topic = 'location.back_in_service' RETURNING event_id"
    )
    place.deliver()
    assert place.deadline(parcel) == first


def test_a_second_fault_before_the_time_came_back_loses_nothing(trip, place) -> None:
    parcel = trip.at_point(trip.book())
    before = place.deadline(parcel)
    for _ in range(2):
        place.step("report-fault")
        place.after(days=1)
        place.step("clear-fault")
    place.deliver()
    assert timedelta(days=2) <= place.deadline(parcel) - before < timedelta(days=2, minutes=1)


def test_a_place_out_of_contact_gives_time_back_and_says_nothing(trip, place) -> None:
    parcel = trip.at_point(trip.book())
    before = place.deadline(parcel)
    place.command("lose_contact")
    place.after(hours=5)
    place.command("regain_contact")
    assert place.deliver() == []
    assert timedelta(hours=5) <= place.deadline(parcel) - before < timedelta(hours=5, minutes=1)


def test_people_hear_when_a_place_out_of_contact_turns_out_to_be_in_fault(trip, place) -> None:
    trip.at_point(trip.book())
    place.command("lose_contact")
    place.step("report-fault")
    assert len(place.deliver()) == 1


def test_a_suspended_place_holds_time_too(trip, place) -> None:
    trip.at_point(trip.book())
    place.command("suspend")
    assert len(place.deliver()) == 1
    place.after(days=30)
    assert place.expire() == 0


def test_nothing_is_said_that_is_no_longer_true(trip, place) -> None:
    trip.at_point(trip.book())
    place.step("report-fault")
    place.step("clear-fault")
    assert [news.collect_by is None for news in place.deliver()] == [False]


def test_a_place_in_fault_checks_no_codes_until_it_is_cleared(trip, place) -> None:
    parcel = trip.at_point(trip.book())
    trip.shop.fetch()
    assert [grant.parcel_id for grant in trip.shop.armed] == [parcel]

    place.step("report-fault")
    trip.shop.fetch()
    assert trip.shop.armed == []

    place.step("clear-fault")
    trip.shop.fetch()
    assert [grant.parcel_id for grant in trip.shop.armed] == [parcel]


def test_what_was_handed_over_all_the_same_is_still_written_down(trip, place) -> None:
    parcel = trip.at_point(trip.book())
    trip.shop.fetch()
    place.step("report-fault")
    trip.shop.enter(parcel, trip.road.code(parcel, "handover"))
    trip.shop.sync()
    assert trip.road.parcel(parcel)["status"] == "DELIVERED"


def released(trip, parcel):
    support = trip.market.service.join(trip.market.admin, "support")
    path = f"/custody-exceptions?parcel_id={parcel}&kind=released_in_fault"
    return support, done(support.get(path))["items"]


def test_what_a_faulty_place_gave_out_stands_and_somebody_looks_at_it(trip, place) -> None:
    parcel = trip.at_point(trip.book())
    code = trip.road.code(parcel, "handover")
    place.step("report-fault")
    trip.clock.advance(timedelta(minutes=5))
    trip.shop.enter(parcel, code)
    assert trip.shop.sync()[-1] == ("APPLIED", None)

    assert trip.road.status(parcel) == "DELIVERED"
    support, [task] = released(trip, parcel)
    assert task["due_at"] is not None
    path = f"/custody-exceptions/{task['id']}/resolve"
    body = {"version": task["version"], "resolution": "Called her, she has it"}
    refused = support.send("POST", path, {**body, "ruling": "rejected"})
    assert refused.status_code == 422
    done(support.send("POST", path, {**body, "ruling": "noted"}))
    assert trip.road.status(parcel) == "DELIVERED"


def test_what_was_given_out_before_or_after_the_fault_is_no_task(trip, place) -> None:
    early, late = (trip.at_point(trip.book()) for _ in range(2))
    codes = {parcel: trip.road.code(parcel, "handover") for parcel in (early, late)}
    trip.shop.has_network = False
    trip.shop.enter(early, codes[early])
    trip.clock.advance(timedelta(minutes=5))
    place.step("report-fault")
    trip.clock.advance(timedelta(minutes=5))
    place.step("clear-fault")
    trip.clock.advance(timedelta(minutes=5))
    trip.shop.enter(late, codes[late])
    trip.shop.has_network = True
    trip.shop.sync()

    for parcel in (early, late):
        assert trip.road.status(parcel) == "DELIVERED"
        assert released(trip, parcel)[1] == []


def test_carrying_parcels_away_from_a_faulty_place_is_no_task(trip, place) -> None:
    parcel = trip.at_point(trip.book())
    place.step("report-fault")
    trip.clock.advance(timedelta(minutes=5))
    trip.rider.take(parcel, trip.shop.holder)
    trip.rider.sync()
    assert released(trip, parcel)[1] == []
