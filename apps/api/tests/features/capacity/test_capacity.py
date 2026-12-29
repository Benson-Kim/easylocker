from collections import Counter
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier
from typing import Any
from uuid import UUID, uuid4

import pytest
from devdb.places import NAIROBI, SIZE, Places

from app.features.capacity.domain.hold import Space
from app.features.capacity.fakes import InMemoryCapacity
from app.features.capacity.ports import ParcelCapacity
from app.features.capacity.wiring import RELEASE_EXPIRED, capacity_commands
from app.shared.access import Permission
from app.shared.errors import AppError
from easylocker_rules import ParcelSize

SMALL = ParcelSize(**SIZE)
HUGE = ParcelSize(5000, 200, 100, 1000)


def reserve(places: Places, location: str, parcel: UUID | None = None) -> UUID:
    parcel = parcel or places.parcel()
    places.run(lambda uow: capacity_commands(uow).reserve(parcel, UUID(location), SMALL))
    return parcel


def occupy(places: Places, location: str, parcel: UUID) -> Any:
    return places.run(lambda uow: capacity_commands(uow).occupy(parcel, UUID(location)))


def release(places: Places, parcel: UUID) -> bool:
    return places.run(lambda uow: capacity_commands(uow).release(parcel))


def refusal(work: Callable[[], object]) -> str:
    try:
        work()
    except AppError as error:
        return error.code
    return "accepted"


def at_once(places: Places, *work: Callable[[], object]) -> Counter[str]:
    """Real transactions on their own connections, started together."""
    together = Barrier(len(work))

    def attempt(one: Callable[[], object]) -> str:
        together.wait()
        return refusal(one)

    with ThreadPoolExecutor(len(work)) as pool:
        return Counter(pool.map(attempt, work))


def occupancy(places: Places, location: str) -> Any:
    return places.operations().get(f"/locations/{location}/occupancy").json()


def offered(places: Places, query: str = "") -> list[str]:
    answer = places.seller().get(f"/destinations?limit=100{query}")
    assert answer.status_code == 200, answer.text
    return [item["id"] for item in answer.json()["items"]]


def drain(places: Places, location: Any) -> Any:
    path = f"/locations/{location['id']}/drain"
    return places.operations().send("POST", path, {"version": location["version"]})


def test_50_reservations_limit_10_point(places: Places) -> None:
    location = places.ready(max_parcels=10)["id"]
    rounds = [9, 9, 9, 9, 9, 5]

    results: Counter[str] = Counter()
    for size in rounds:
        results += at_once(places, *[lambda: reserve(places, location)] * size)

    assert results == {"accepted": 10, "location_full": 40}
    assert occupancy(places, location)["reserved"] == 10


def test_two_reservations_for_the_last_place(places: Places) -> None:
    for _ in range(5):
        location = places.ready(max_parcels=1)["id"]

        results = at_once(places, *[lambda place=location: reserve(places, place)] * 2)

        assert results == {"accepted": 1, "location_full": 1}


def test_parcel_cannot_hold_twice(places: Places) -> None:
    host, parcel = places.host(), places.parcel()
    here, there = places.ready(host)["id"], places.ready(host)["id"]

    results = at_once(
        places,
        lambda: reserve(places, here, parcel),
        lambda: reserve(places, there, parcel),
    )

    assert results.pop("accepted") == 1
    assert set(results) <= {"parcel_already_held", "parcel_moved"}
    assert occupancy(places, here)["reserved"] + occupancy(places, there)["reserved"] == 1


def test_reserving_again_changes_nothing(places: Places) -> None:
    location = places.ready(max_parcels=1)["id"]
    parcel = reserve(places, location)

    reserve(places, location, parcel)

    assert occupancy(places, location)["reserved"] == 1


def test_an_expired_reservation_frees_the_place_even_before_the_job(places: Places) -> None:
    location = places.ready(max_parcels=1)["id"]
    first = reserve(places, location)
    places.clock.advance(timedelta(hours=24) - timedelta(seconds=1))
    assert refusal(lambda: reserve(places, location)) == "location_full"
    places.clock.advance(timedelta(seconds=1))

    reserve(places, location)

    assert RELEASE_EXPIRED.run(places.transactions, places.clock) == 1
    assert RELEASE_EXPIRED.run(places.transactions, places.clock) == 0
    assert not release(places, first)
    assert occupancy(places, location)["reserved"] == 1


def test_two_workers_may_release_expired_places_at_once(places: Places) -> None:
    location = places.ready()["id"]
    for _ in range(3):
        reserve(places, location)
    places.clock.advance(timedelta(days=2))
    released: list[int] = []

    at_once(
        places,
        *[lambda: released.append(RELEASE_EXPIRED.run(places.transactions, places.clock))] * 2,
    )

    assert sorted(released) == [0, 3]


def test_the_reservation_time_is_a_setting(places: Places) -> None:
    location = places.ready()["id"]
    body = {"version": 0, "value": 2, "location_id": location}
    places.operations().send("PUT", "/settings/capacity.reservation_hours", body)

    parcel = places.parcel()
    ends = places.run(lambda uow: capacity_commands(uow).reserve(parcel, UUID(location), SMALL))

    assert ends == places.clock.now() + timedelta(hours=2)


def test_an_arrival_is_a_fact_even_when_the_location_is_full(places: Places) -> None:
    location = places.ready(max_parcels=1)["id"]
    parcel = reserve(places, location)

    expected = occupy(places, location, parcel)
    stray = occupy(places, location, places.parcel())

    assert (expected.unexpected, expected.over_limit) == (False, False)
    assert (stray.unexpected, stray.over_limit) == (True, True)
    assert occupancy(places, location)["occupied"] == 2


def test_an_arrival_elsewhere_moves_the_place(places: Places) -> None:
    host = places.host()
    planned, actual = places.ready(host)["id"], places.ready(host)["id"]
    parcel = reserve(places, planned)

    assert occupy(places, actual, parcel).unexpected

    assert occupancy(places, planned)["reserved"] == 0
    assert occupancy(places, actual)["occupied"] == 1


def test_evidence_keeps_its_place(places: Places) -> None:
    location = places.ready(max_parcels=1)["id"]
    parcel = reserve(places, location)
    keep = lambda: places.run(  # noqa: E731
        lambda uow: capacity_commands(uow).keep_as_evidence(parcel)
    )
    assert refusal(keep) == "parcel_not_there"
    occupy(places, location, parcel)

    assert refusal(keep) == "accepted"

    places.clock.advance(timedelta(days=30))
    assert RELEASE_EXPIRED.run(places.transactions, places.clock) == 0
    assert refusal(lambda: reserve(places, location)) == "location_full"


def test_drain_then_inactive(places: Places) -> None:
    location = places.ready()
    path = location["id"]
    coming, inside = reserve(places, path), reserve(places, path)
    occupy(places, path, inside)

    assert drain(places, location).json()["status"] == "draining"

    assert refusal(lambda: reserve(places, path)) == "location_not_accepting"
    assert not occupy(places, path, coming).unexpected
    assert release(places, inside)
    assert occupancy(places, path)["status"] == "draining"
    assert release(places, coming)
    assert occupancy(places, path)["status"] == "inactive"


def passing(places: Places, location: str) -> UUID:
    """A parcel that is there on its way to another place."""
    parcel = places.parcel()
    places.run(
        lambda uow: capacity_commands(uow).pass_through(
            parcel, UUID(location), keep_reservation=True
        )
    )
    return parcel


def test_a_parcel_on_its_way_through_keeps_a_location_open(places: Places) -> None:
    location = places.ready()
    parcel = passing(places, location["id"])

    assert drain(places, location).json()["status"] == "draining"

    assert places.run(lambda uow: capacity_commands(uow).vacate(parcel))
    assert occupancy(places, location["id"])["status"] == "inactive"


def test_parcels_on_their_way_through_count_against_the_agreed_limit(places: Places) -> None:
    host = places.host()
    location = places.ready(host, max_parcels=2)["id"]
    inside = [passing(places, location)]
    assert offered(places) == [location]
    inside.append(reserve(places, location))

    assert offered(places) == []
    assert refusal(lambda: reserve(places, location)) == "location_full"
    held = occupancy(places, location)
    assert (held["reserved"], held["occupied"]) == (1, 1)

    pages, cursor = [], ""
    for _ in inside:
        page = host.get(f"/locations/{location}/holds?limit=1{cursor}").json()
        pages += [(item["parcel_id"], item["kind"]) for item in page["items"]]
        cursor = f"&cursor={page['next_cursor']}"
    assert sorted(pages) == sorted([(str(inside[0]), "occupied"), (str(inside[1]), "reserved")])
    assert page["next_cursor"] is None


def test_closing_and_an_arrival_on_the_way_through_wait_for_each_other(places: Places) -> None:
    for _ in range(5):
        location = places.ready()
        parcel = passing(places, location["id"])
        results = at_once(
            places,
            lambda place=location: drain(places, place),
            lambda place=location: passing(places, place["id"]),
        )
        assert results == {"accepted": 2}
        places.run(lambda uow, one=parcel: capacity_commands(uow).vacate(one))
        assert occupancy(places, location["id"])["status"] == "draining"


def test_an_empty_location_closes_at_once(places: Places) -> None:
    location = places.ready()

    answer = drain(places, location)

    assert (answer.status_code, answer.json()["status"]) == (200, "inactive")
    stale = drain(places, location)
    assert stale.status_code == 409
    assert stale.json()["error"]["clash"]["values"]["status"] == "inactive"


def test_the_last_reservation_running_out_closes_a_draining_location(places: Places) -> None:
    location = places.ready()
    reserve(places, location["id"])
    drain(places, location)

    places.clock.advance(timedelta(days=2))
    RELEASE_EXPIRED.run(places.transactions, places.clock)

    assert occupancy(places, location["id"])["status"] == "inactive"


def test_draining_full_closed_never_offered(places: Places) -> None:
    host, staff = places.host(), places.operations()
    good = places.ready(host)["id"]
    full = places.ready(host, max_parcels=1)["id"]
    draining = places.ready(host)
    faulty = places.ready(host)
    places.register(host)
    for location in (full, draining["id"]):
        reserve(places, location)
    drain(places, draining)
    staff.send("POST", f"/locations/{faulty['id']}/report-fault", {"version": 3})

    assert offered(places) == [good]
    assert offered(places, f"&latitude={NAIROBI['latitude']}&longitude=36.8") == [good]
    for closed in (draining["id"], faulty["id"]):
        assert refusal(lambda place=closed: reserve(places, place)) == "location_not_accepting"


def test_point_limit_stops_offers(places: Places) -> None:
    location = places.ready(max_parcels=2)["id"]
    reserve(places, location)
    assert offered(places) == [location]

    places.new_terms(location, max_parcels=1)

    assert offered(places) == []
    assert refusal(lambda: reserve(places, location)) == "location_full"


def test_a_parcel_that_does_not_fit_is_not_reserved(places: Places) -> None:
    location = UUID(places.ready()["id"])

    refused = refusal(
        lambda: places.run(lambda uow: capacity_commands(uow).reserve(uuid4(), location, HUGE))
    )

    assert refused == "parcel_does_not_fit"
    assert offered(places, "&length_mm=5000&width_mm=200&height_mm=100&weight_g=1") == []


def test_a_hub_is_never_a_destination(places: Places) -> None:
    places.ready(kind="hub")

    assert offered(places) == []


def test_a_seller_sees_only_what_a_seller_may_see(places: Places) -> None:
    places.ready()

    [item] = places.seller().get("/destinations").json()["items"]

    assert set(item) == {
        "id",
        "kind",
        "name",
        "area",
        "address",
        "landmark",
        "position",
        "timezone",
        "capabilities",
        "max_parcel",
        "open_now",
        "schedule",
        "distance_m",
    }
    assert places.seller().get("/locations").status_code == 403
    assert places.host().get("/destinations").status_code == 403


def test_nearest_first_across_pages(places: Places) -> None:
    host = places.host()
    offsets = [0.004, 0.001, 0.003, 0.002, 1.0]
    made = {
        offset: places.ready(host, position={"latitude": 0.0, "longitude": 36 + offset})["id"]
        for offset in offsets
    }
    query = "/destinations?latitude=0&longitude=36&limit=2"
    seller = places.seller()

    first = seller.get(query).json()
    second = seller.get(f"{query}&cursor={first['next_cursor']}").json()

    items = first["items"] + second["items"]
    assert [item["id"] for item in items] == [made[key] for key in (0.001, 0.002, 0.003, 0.004)]
    assert [item["distance_m"] for item in items] == pytest.approx([111, 222, 334, 445], abs=2)
    assert second["next_cursor"] is None


@pytest.mark.parametrize(
    "query",
    ["latitude=1", "latitude=91&longitude=0", "latitude=0&longitude=0&cursor=bm9wZQ", "limit=0"],
)
def test_bad_destination_queries_are_refused(places: Places, query: str) -> None:
    assert places.seller().get(f"/destinations?{query}").status_code == 422


def test_holds_are_listed_for_the_host_only(places: Places) -> None:
    host = places.host()
    location = places.ready(host)["id"]
    parcel = reserve(places, location)

    listed = host.get(f"/locations/{location}/holds").json()["items"]

    assert [(item["parcel_id"], item["kind"]) for item in listed] == [(str(parcel), "reserved")]
    operator = places.person({Permission.LOCATIONS_READ})
    assert operator.get(f"/locations/{location}/holds").status_code == 404


class Real:
    """The real commands, each call in a transaction of its own."""

    def __init__(self, places: Places) -> None:
        self._places = places

    def __getattr__(self, name: str) -> Any:
        return lambda *sent, **named: self._places.run(
            lambda uow: getattr(capacity_commands(uow), name)(*sent, **named)
        )


@pytest.mark.parametrize("real", [True, False], ids=["real", "fake"])
def test_both_parcel_capacities_answer_alike(places: Places, real: bool) -> None:
    here, there, shut = uuid4(), uuid4(), uuid4()
    one, two = uuid4(), uuid4()
    capacity: ParcelCapacity
    if real:
        host = places.host()
        here = UUID(places.ready(host, max_parcels=1)["id"])
        there = UUID(places.ready(host, max_parcels=1)["id"])
        shut = UUID(places.register(host)["id"])
        one, two = places.parcel(), places.parcel()
        capacity = Real(places)
    else:
        capacity = fake = InMemoryCapacity(places.clock)
        for place, takes in ((here, True), (there, True), (shut, False)):
            limit = ParcelSize(600, 200, 100, 10_000)
            fake.put(
                place,
                Space.counted(
                    accepts_new_parcels=takes, max_parcel=limit, max_parcels=1, has_a_permit=True
                ),
            )

    assert capacity.reserve(one, here, SMALL) == places.clock.now() + timedelta(hours=24)
    assert refusal(lambda: capacity.reserve(one, here, SMALL)) == "accepted"
    assert refusal(lambda: capacity.reserve(one, there, SMALL)) == "parcel_already_held"
    assert refusal(lambda: capacity.reserve(two, here, SMALL)) == "location_full"
    assert refusal(lambda: capacity.reserve(two, shut, SMALL)) == "location_not_accepting"
    assert refusal(lambda: capacity.reserve(two, there, HUGE)) == "parcel_does_not_fit"
    assert refusal(lambda: capacity.reserve(two, uuid4(), SMALL)) == "not_found"
    assert refusal(lambda: capacity.keep_as_evidence(one)) == "parcel_not_there"
    assert capacity.vacate(one) is False
    assert capacity.occupy(one, here).unexpected is False
    assert capacity.occupy(two, here).over_limit is True
    assert refusal(lambda: capacity.reserve(one, here, SMALL)) == "parcel_already_held"
    assert capacity.release(one) is True
    assert capacity.release(one) is False
    assert capacity.vacate(two) is True
    assert capacity.vacate(two) is False
    capacity.reserve(one, there, SMALL)
    assert capacity.pass_through(one, here, keep_reservation=True).over_limit is False
    assert refusal(lambda: capacity.reserve(two, here, SMALL)) == "location_full"
    assert capacity.pass_through(two, here, keep_reservation=True).over_limit is True
    assert capacity.vacate(two) is True
    assert capacity.vacate(two) is False
    assert capacity.occupy(one, there).unexpected is False
    capacity.reserve(two, here, SMALL)
    capacity.pass_through(two, there, keep_reservation=False)
    capacity.release(one)
    capacity.reserve(one, here, SMALL)
    assert capacity.release(two) is True
    assert capacity.release(two) is False
    assert capacity.keep_until_arrival(one, here, SMALL) is True
    places.clock.advance(timedelta(days=30))
    assert refusal(lambda: capacity.reserve(two, here, SMALL)) == "location_full"
    assert capacity.keep_until_arrival(two, here, SMALL) is False
    assert capacity.keep_until_arrival(two, there, SMALL) is True
    assert capacity.occupy(one, here).unexpected is False
