"""What custody events do to the places at locations, with the real capacity feature."""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import datetime, time, timedelta, timezone
from decimal import Decimal
from uuid import UUID, uuid4

import pytest
from devdb.custody import custody_world, in_ms

from app.features.capacity.tables import CapacityHoldRow
from app.features.capacity.wiring import RELEASE_EXPIRED
from app.features.locations.tables import OpeningHoursRow, PointTermsRow
from app.features.parcels.adapters import SqlParcels
from app.features.parcels.consumers import parcel_consumers
from app.features.parcels.domain.money import Money
from app.partners import PARCEL_PARTNERS
from app.partners.payments import KnownPayments
from app.shared.consumers import Consumers, Lane
from device_sim.payloads import HolderRef
from easylocker_rules import Grant
from worker.delivery import LaneWorker


def add(world, row):
    with world.kernel.transactions.sessions.begin() as session:
        session.add(row)


def reserve(world, parcel, place, *, kind="reserved"):
    now = world.clock.now()
    add(
        world,
        CapacityHoldRow(
            id=uuid4(),
            parcel_id=UUID(parcel),
            location_id=UUID(place.id),
            kind=kind,
            size_class="any",
            expires_at=now + timedelta(days=1) if kind == "reserved" else None,
            created_at=now,
            updated_at=now,
        ),
    )


def places_of(world, parcel):
    """Every place it holds now. There is never more than one."""
    found = world.rows(
        "SELECT location_id, kind FROM capacity_hold WHERE parcel_id = %s AND released_at IS NULL",
        UUID(parcel),
    )
    return [(str(row["location_id"]), row["kind"]) for row in found]


def code_for(crew, parcel):
    now = crew.now_ms()
    code = Grant(str(uuid4()), parcel, None, "HANDOVER", now, now + 3_600_000, 3_600_000)
    crew.world.partners.grants.issue(code)
    return code.id


def deadline_of(world, parcel):
    return world.rows("SELECT pickup_deadline FROM parcel WHERE id = %s", UUID(parcel))[0][
        "pickup_deadline"
    ]


@pytest.fixture
def trip(crew):
    """A rider with a parcel that has a place reserved at the shop."""
    rider, shop = crew.phone(), crew.desk()
    parcel = crew.parcel(rider.holder, to=shop.holder)
    reserve(crew.world, parcel, shop.holder)
    return rider, shop, parcel


def test_an_arrival_takes_the_reserved_place(crew, trip):
    rider, shop, parcel = trip
    assert crew.outcomes(crew.send(rider, crew.move(rider, parcel, rider, shop))) == [
        ("APPLIED", None)
    ]
    assert crew.world.holder_of(parcel)[0] == "AT_POINT"
    assert places_of(crew.world, parcel) == [(shop.holder.id, "occupied")]
    (told,) = crew.world.rows("SELECT data FROM parcel_event WHERE type = 'ParcelAtPoint'")
    assert told["data"]["over_capacity"] is False


def test_a_hub_on_the_way_does_not_cost_the_place_at_the_destination(crew, trip):
    rider, shop, parcel = trip
    hub, next_rider = crew.desk(), crew.phone()
    crew.send(rider, crew.move(rider, parcel, rider, hub))
    assert crew.world.holder_of(parcel)[0] == "AT_HUB"
    assert places_of(crew.world, parcel) == [(shop.holder.id, "reserved")]
    crew.send(hub, crew.move(hub, parcel, hub, next_rider))
    assert places_of(crew.world, parcel) == [(shop.holder.id, "reserved")]
    crew.send(next_rider, crew.move(next_rider, parcel, next_rider, shop))
    assert places_of(crew.world, parcel) == [(shop.holder.id, "occupied")]


def booked(crew, to, *, reserved=True):
    seller = HolderRef(kind="SELLER", id=str(uuid4()))
    parcel = crew.parcel(seller, "READY", to=to.holder)
    if reserved:
        reserve(crew.world, parcel, to.holder)
    return parcel


def collect(crew, unit, parcel):
    """The seller gives the parcel to this rider or shop."""
    now, (_, kind, seller) = crew.now_ms(), crew.world.holder_of(parcel)
    code = Grant(str(uuid4()), parcel, None, "COLLECT", now, now + 3_600_000, 3_600_000)
    crew.world.partners.grants.issue(code)
    given = HolderRef(kind=kind, id=seller)
    event = crew.move(unit, parcel, given, unit, kind="COLLECT", grant_id=code.id)
    assert crew.outcomes(crew.send(unit, event)) == [("APPLIED", None)]


def agree(crew, place, max_parcels):
    now = crew.world.clock.now()
    add(
        crew.world,
        PointTermsRow(
            id=uuid4(),
            location_id=UUID(place.id),
            commission_per_parcel=Decimal(20),
            currency="KES",
            max_parcels=max_parcels,
            max_hold_days=7,
            effective_from=now.date(),
            version=1,
            created_at=now,
            updated_at=now,
        ),
    )


def run_out(crew):
    crew.world.clock.advance(timedelta(days=3))
    return RELEASE_EXPIRED.run(crew.world.kernel.transactions, crew.world.clock)


def told_lost(crew):
    """The parcels whose sellers hear that no place is kept."""
    sent = []

    class Notices:
        def place_lost(self, notice, **_):
            sent.append(str(notice.parcel_id))

    consumers = Consumers(parcel_consumers(PARCEL_PARTNERS, lambda uow: Notices()))
    transactions = crew.world.kernel.transactions
    worker = LaneWorker(transactions, consumers, crew.world.clock, lane=Lane.MESSAGE)
    while worker.deliver_next():
        pass
    return sent


def test_a_place_is_kept_for_as_long_as_the_parcel_is_on_the_road(crew):
    shop, hub, rider = crew.desk(), crew.desk(), crew.phone()
    agree(crew, shop.holder, max_parcels=1)
    parcel = booked(crew, to=shop)
    collect(crew, rider, parcel)

    assert run_out(crew) == 0
    crew.send(rider, crew.move(rider, parcel, rider, hub))
    assert run_out(crew) == 0
    assert places_of(crew.world, parcel) == [(shop.holder.id, "reserved")]

    crew.send(hub, crew.move(hub, parcel, hub, shop))
    crew.send(shop, crew.move(shop, parcel, hub, shop))
    (told,) = crew.world.rows("SELECT data FROM parcel_event WHERE type = 'ParcelAtPoint'")
    assert told["data"]["over_capacity"] is False
    assert told_lost(crew) == []


def test_a_drop_off_elsewhere_keeps_the_place_too(crew):
    shop, end = crew.desk(), crew.desk()
    parcel = booked(crew, to=end)
    collect(crew, shop, parcel)

    assert run_out(crew) == 0
    assert places_of(crew.world, parcel) == [(end.holder.id, "reserved")]


def test_collecting_takes_a_place_again_that_ran_out(crew):
    shop, rider = crew.desk(), crew.phone()
    agree(crew, shop.holder, max_parcels=1)
    parcel = booked(crew, to=shop)
    assert run_out(crew) == 1
    assert told_lost(crew) == [parcel]

    collect(crew, rider, parcel)

    assert places_of(crew.world, parcel) == [(shop.holder.id, "reserved")]
    assert run_out(crew) == 0
    assert told_lost(crew) == []


def test_the_seller_hears_that_a_parcel_on_the_road_has_no_place(crew):
    shop, rider = crew.desk(), crew.phone()
    agree(crew, shop.holder, max_parcels=1)
    parcel, other = booked(crew, to=shop), booked(crew, to=shop, reserved=False)
    crew.world.clock.advance(timedelta(days=1))
    reserve(crew.world, other, shop.holder)

    collect(crew, rider, parcel)

    assert places_of(crew.world, parcel) == []
    assert places_of(crew.world, other) == [(shop.holder.id, "reserved")]
    assert crew.world.holder_of(parcel)[0] == "IN_TRANSIT"
    assert told_lost(crew) == [parcel]


def close(crew, unit):
    """Asks to close the place this device belongs to, and says what it became."""
    path = f"/locations/{unit.holder.id}"
    staff = crew.world.caller("operations")
    sent = {"version": staff.get(path).json()["version"]}
    answer = staff.send("POST", f"{path}/drain", sent)
    assert answer.status_code == 200, answer.text
    return answer.json()["status"]


def state_of(crew, unit):
    found = crew.world.rows("SELECT status FROM location WHERE id = %s", UUID(unit.holder.id))
    return found[0]["status"]


def test_a_hub_closes_only_when_the_last_parcel_on_its_way_through_has_left(crew, trip):
    rider, shop, parcel = trip
    hub = crew.desk()
    crew.send(rider, crew.move(rider, parcel, rider, hub))

    assert close(crew, hub) == "draining"

    crew.send(hub, crew.move(hub, parcel, hub, rider))
    assert state_of(crew, hub) == "inactive"
    assert places_of(crew.world, parcel) == [(shop.holder.id, "reserved")]


def test_a_shop_holding_a_drop_off_for_another_place_stays_open(crew):
    shop, end = crew.desk(), crew.desk()
    parcel = booked(crew, to=end)
    collect(crew, shop, parcel)

    assert close(crew, shop) == "draining"

    crew.send(shop, crew.move(shop, parcel, shop, end))
    crew.send(end, crew.move(end, parcel, shop, end))
    assert state_of(crew, shop) == "inactive"
    assert places_of(crew.world, parcel) == [(end.holder.id, "occupied")]


def test_a_parcel_on_its_way_back_counts_where_it_waits(crew):
    rider, hub, leg = crew.phone(), crew.desk(), str(uuid4())
    parcel = crew.world.parcel("RETURNING", rider.holder.to_rule(), legs={leg: "RETURN"})
    back = crew.move(rider, parcel, rider, hub, kind="RETURN", leg_id=leg)
    assert crew.outcomes(crew.send(rider, back)) == [("APPLIED", None)]

    assert close(crew, hub) == "draining"


def test_an_arrival_without_a_place_is_still_an_arrival(crew):
    rider, shop = crew.phone(), crew.desk()
    parcel = crew.parcel(rider.holder, to=shop.holder)
    crew.send(rider, crew.move(rider, parcel, rider, shop))
    assert places_of(crew.world, parcel) == [(shop.holder.id, "occupied")]
    (told,) = crew.world.rows("SELECT data FROM parcel_event WHERE type = 'ParcelAtPoint'")
    assert told["data"]["over_capacity"] is True


def test_leaving_frees_the_place(crew):
    rider, shop = crew.phone(), crew.desk()
    parcel = crew.parcel(shop.holder, "AT_POINT", to=shop.holder)
    reserve(crew.world, parcel, shop.holder, kind="occupied")
    crew.send(shop, crew.move(shop, parcel, shop, rider))
    assert places_of(crew.world, parcel) == []


def test_a_parcel_put_back_keeps_its_place_as_evidence(crew):
    shop = crew.desk()
    parcel = crew.parcel(shop.holder, "AT_POINT", to=shop.holder)
    reserve(crew.world, parcel, shop.holder, kind="occupied")
    recipient = HolderRef(kind="RECIPIENT", id=parcel)
    code = code_for(crew, parcel)
    handed = crew.move(shop, parcel, shop, recipient, kind="HANDOVER", grant_id=code)
    assert crew.outcomes(crew.send(shop, handed)) == [("APPLIED", None)]
    assert places_of(crew.world, parcel) == []
    back = crew.move(shop, parcel, recipient, shop, kind="PUT_BACK", item_inside=True)
    assert crew.outcomes(crew.send(shop, back)) == [("APPLIED", None)]
    assert places_of(crew.world, parcel) == [(shop.holder.id, "evidence")]


def test_the_place_and_the_event_commit_together(crew, trip, monkeypatch, rows):
    rider, shop, parcel = trip
    event = crew.move(rider, parcel, rider, shop)

    def fails(*_, **__):
        raise RuntimeError("after the place was taken")

    with monkeypatch.context() as broken:
        broken.setattr("app.partners.custody.journal", fails)
        assert crew.world.post(rider.id, crew.batch(rider, event)).status_code == 500
    assert places_of(crew.world, parcel) == [(shop.holder.id, "reserved")]
    assert crew.world.holder_of(parcel)[2] == rider.holder.id
    assert rows("custody_event") == 0
    crew.send(rider, event)
    assert places_of(crew.world, parcel) == [(shop.holder.id, "occupied")]


def test_two_arrivals_at_once_take_two_places(crew):
    shop = crew.desk()
    agree(crew, shop.holder, max_parcels=1)
    riders = [crew.phone() for _ in range(4)]
    parcels = [crew.parcel(rider.holder, to=shop.holder) for rider in riders]
    batches = [
        (rider.id, crew.batch(rider, crew.move(rider, parcel, rider, shop)))
        for rider, parcel in zip(riders, parcels, strict=True)
    ]
    with ThreadPoolExecutor(4) as pool:
        answers = list(pool.map(lambda sent: crew.world.post(*sent), batches))
    assert [answer.status_code for answer in answers] == [200] * 4
    assert [places_of(crew.world, parcel) for parcel in parcels] == [
        [(shop.holder.id, "occupied")]
    ] * 4
    over = crew.world.rows("SELECT snapshot FROM audit_entry WHERE action = 'capacity.occupied'")
    assert sorted(row["snapshot"]["over_limit"] for row in over) == [False, True, True, True]


def test_the_time_to_collect_counts_opening_hours(crew, trip):
    rider, shop, parcel = trip
    open_every_day(crew, shop.holder, time(8), time(20))
    at(crew, 2030, 3, 4, 7)
    crew.send(rider, crew.move(rider, parcel, rider, shop))
    assert deadline_of(crew.world, parcel) == datetime(2030, 3, 8, 7, tzinfo=timezone.utc)


def open_every_day(crew, place, opens, closes):
    for weekday in range(7):
        add(
            crew.world,
            OpeningHoursRow(
                id=uuid4(),
                location_id=UUID(place.id),
                schedule_version=0,
                weekday=weekday,
                opens=opens,
                closes=closes,
                created_at=crew.world.clock.now(),
            ),
        )


def at(crew, *when):
    crew.world.clock.advance(datetime(*when, tzinfo=timezone.utc) - crew.world.clock.now())


def by_the_clock_of(crew, unit, *when):
    """What this device's clock says from now on."""
    clock = unit.device.clock
    clock.shift(in_ms(datetime(*when, tzinfo=timezone.utc)) - clock.now_ms())


def test_a_clock_that_was_reset_does_not_shorten_the_time_to_collect(crew):
    rider, shop = crew.phone(), crew.desk()
    parcel = crew.parcel(rider.holder, to=shop.holder)
    open_every_day(crew, shop.holder, time(8), time(18))
    at(crew, 2030, 3, 4, 5)
    by_the_clock_of(crew, shop, 2015, 1, 1)

    answer = crew.send(shop, crew.move(shop, parcel, rider, shop))

    assert crew.outcomes(answer) == [("APPLIED", None)]
    assert deadline_of(crew.world, parcel) == datetime(2030, 3, 6, 9, tzinfo=timezone.utc)
    (kept,) = crew.world.rows("SELECT occurred_at FROM custody_event")
    assert kept["occurred_at"] == datetime(2015, 1, 1, tzinfo=timezone.utc)


def test_an_arrival_with_a_clock_known_to_be_wrong_counts_from_its_receipt(crew):
    rider, shop = crew.phone(), crew.desk()
    parcel = crew.parcel(rider.holder, to=shop.holder)
    crew.send(shop, crew.beat(shop))
    crew.world.clock.advance(timedelta(days=21))
    by_the_clock_of(crew, shop, 2015, 1, 1)

    crew.send(shop, crew.move(shop, parcel, rider, shop))

    assert deadline_of(crew.world, parcel) == crew.world.clock.now() + timedelta(hours=48)


@pytest.mark.parametrize(("late", "left"), [(10, 38), (30, 24), (71, 24)])
def test_a_recipient_told_late_still_has_a_day_of_opening_hours(crew, late, left):
    """The shop had no network. The parcel arrived when its device says, and the recipient hears
    of it only now."""
    rider, shop = crew.phone(), crew.desk()
    parcel = crew.parcel(rider.holder, to=shop.holder)
    arrival = crew.move(shop, parcel, rider, shop)
    crew.world.clock.advance(timedelta(hours=late))

    crew.send(shop, arrival)

    assert deadline_of(crew.world, parcel) == crew.world.clock.now() + timedelta(hours=left)


def test_the_shortest_notice_is_a_setting(crew):
    rider, shop = crew.phone(), crew.desk()
    parcel = crew.parcel(rider.holder, to=shop.holder)
    body = {"version": 0, "value": 36, "location_id": shop.holder.id}
    changed = crew.world.caller("operations").send(
        "PUT", "/settings/pickup.minimum_notice_hours", body
    )
    assert changed.status_code == 200, changed.text
    arrival = crew.move(shop, parcel, rider, shop)
    crew.world.clock.advance(timedelta(hours=40))

    crew.send(shop, arrival)

    assert deadline_of(crew.world, parcel) == crew.world.clock.now() + timedelta(hours=36)


def test_a_place_without_opening_hours_counts_around_the_clock(crew, trip):
    rider, shop, parcel = trip
    crew.send(rider, crew.move(rider, parcel, rider, shop))
    assert deadline_of(crew.world, parcel) == crew.world.clock.now() + timedelta(hours=48)


class TestAsDeployed:
    @pytest.fixture
    def world(self, database, clock):
        yield from custody_world(database, clock, as_deployed=True)

    def test_hand_offs_without_codes_are_applied(self, crew, trip):
        rider, shop, parcel = trip
        assert crew.outcomes(crew.send(rider, crew.move(rider, parcel, rider, shop))) == [
            ("APPLIED", None)
        ]
        assert places_of(crew.world, parcel) == [(shop.holder.id, "occupied")]

    def test_a_code_that_was_never_issued_is_refused(self, crew):
        shop = crew.desk()
        parcel = crew.parcel(shop.holder, "AT_POINT", to=shop.holder)
        recipient = HolderRef(kind="RECIPIENT", id=parcel)
        event = crew.move(shop, parcel, shop, recipient, kind="HANDOVER", grant_id=str(uuid4()))
        assert crew.outcomes(crew.send(shop, event)) == [("CONFLICT", "BAD_GRANT")]
        assert crew.world.holder_of(parcel)[2] == shop.holder.id


@pytest.mark.parametrize(
    ("status", "fee", "settled"),
    [("BOOKED", 30, False), ("BOOKED", 0, True), ("READY", 30, True), ("IN_TRANSIT", 30, True)],
)
def test_nobody_is_said_to_have_paid(crew, status, fee, settled):
    parcel = crew.parcel(crew.phone().holder)
    record = crew.world.run(
        lambda uow: (
            SqlParcels(uow.session, crew.world.clock.now).get_for_custody(UUID(parcel)).record
        )
    )
    price = replace(record.price, platform_fee=Money(Decimal(fee), "KES"))
    asked = replace(record, status=status, price=price)
    facts = crew.world.run(lambda uow: KnownPayments(uow.session).facts_for(asked))
    assert facts.platform_fee_settled is settled
    assert facts.pay_on_delivery is None
