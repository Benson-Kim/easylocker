"""The buyer hears who took their parcel when it was somebody else. By name only when it was the one
they named, because a name the shop still had from before is not their wish any more."""

from datetime import timedelta
from uuid import UUID

import pytest
from devdb.identity import done
from devdb.written import without_random

from app.features.buyers.adapters import SqlWhatTheySaid
from app.features.custody.domain.payloads import ACCEPTS, read_payload
from device_sim.payloads import TakenBy

BUYER = "5678"
APPLIED = ("APPLIED", None)
NAMED, OTHER = "NAMED", "OTHER"


@pytest.fixture
def waiting(trip, post) -> str:
    parcel = trip.at_point(trip.book())
    post.arrive()
    trip.clock.advance(timedelta(minutes=10))
    post.clear()
    return parcel


@pytest.fixture
def let(trip, post):
    """The buyer lets somebody collect. Answers since when, as the shop's phone reads it."""

    def named(parcel: str, name: str | None = "Mary Wanjiku") -> int:
        def said(uow, _):
            kept = SqlWhatTheySaid(uow.session, uow.context.now())
            known = kept.lock(UUID(parcel))
            known.collector_name = name
            known.collector_at = uow.context.now() if name else None
            kept.save(known)

        post._with(said)
        return trip.road.now_ms()

    return named


@pytest.fixture
def took(trip, post):
    def handed_over(
        parcel: str, who: str, since: int | None = None, id_seen: bool | None = None
    ) -> list[str]:
        code = trip.road.code(parcel, "handover")
        taken = TakenBy(who=who, named_since_ms=since, id_seen=id_seen)
        assert trip.shop.enter(parcel, code, taken_by=taken).outcome == "ACCEPTED"
        assert trip.shop.sync()[-1] == APPLIED
        post.work()
        return post.to(BUYER)

    return handed_over


def test_the_one_they_named_is_said_by_name(trip, waiting, let, took, query) -> None:
    [text] = took(waiting, NAMED, let(waiting))
    assert "Mary Wanjiku collected parcel" in text
    assert "as you allowed" in text
    assert trip.road.status(waiting) == "DELIVERED"
    assert query("SELECT taken_by FROM custody_event WHERE kind = 'HANDOVER'") == [(NAMED,)]


@pytest.mark.parametrize("id_seen", [True, False, None])
def test_that_the_buyer_came_themselves_is_on_record_and_nobody_is_told(
    trip, post, waiting, query, id_seen
) -> None:
    taken = TakenBy(who="RECIPIENT", id_seen=id_seen)
    code = trip.road.code(waiting, "handover")
    assert trip.shop.enter(waiting, code, taken_by=taken).outcome == "ACCEPTED"
    assert trip.shop.sync()[-1] == APPLIED
    post.work()
    assert post.to(BUYER) == []
    assert _kept(query) == [("RECIPIENT", id_seen)]
    assert trip.road.status(waiting) == "DELIVERED"


@pytest.mark.parametrize("id_seen", [True, False])
def test_an_id_refuses_nobody_and_only_yes_or_no_is_kept(waiting, took, query, id_seen) -> None:
    [text] = took(waiting, OTHER, id_seen=id_seen)
    assert "somebody with your code" in text
    assert _kept(query) == [(OTHER, id_seen)]


def test_a_phone_that_was_not_taught_the_question_about_an_id_is_still_read(
    trip, waiting, query
) -> None:
    trip.shop.fetch()
    [grant] = [one for one in trip.shop.armed if one.parcel_id == waiting]
    movement = {
        "parcel_id": waiting,
        "leg_id": grant.leg_id,
        "from_holder": grant.from_holder.to_wire(),
        "to_holder": grant.to_holder.to_wire(),
        "handover_id": grant.handover_id,
        "grant_id": grant.grant_id,
        "position_hash": None,
        "distance_to_place_m": None,
        "evidence_refs": [],
        "taken_by": {"who": OTHER, "named_since_ms": None},
    }
    trip.shop.device.record_unchecked("HANDOVER", movement)
    assert trip.shop.sync()[-1] == APPLIED
    assert _kept(query) == [(OTHER, None)]


def test_nobody_was_asked_is_not_the_same_as_the_buyer_came(trip, waiting, query) -> None:
    trip.shop.enter(waiting, trip.road.code(waiting, "handover"))
    trip.shop.sync()
    assert _kept(query) == [(None, None)]


def _kept(query):
    return query("SELECT taken_by, id_seen FROM custody_event WHERE kind = 'HANDOVER'")


def test_somebody_else_with_the_code_is_not_given_a_name(waiting, let, took) -> None:
    let(waiting)
    [text] = took(waiting, OTHER)
    assert "Mary" not in text
    assert "somebody with your code collected parcel" in text
    assert "not the one you named" in text


def test_a_name_from_before_the_buyer_changed_it_is_not_said(trip, waiting, let, took) -> None:
    old = let(waiting)
    trip.clock.advance(timedelta(minutes=5))
    let(waiting, "Grace Njeri")
    [text] = took(waiting, NAMED, old)
    assert "Mary" not in text
    assert "Grace" not in text
    assert "not the one you named" in text


def test_a_name_that_was_taken_back_is_not_said(trip, waiting, let, took) -> None:
    old = let(waiting)
    let(waiting, None)
    [text] = took(waiting, NAMED, old)
    assert "Mary" not in text
    assert "somebody with your code" in text
    assert "you named" not in text


def test_a_name_of_the_phone_before_is_not_said_to_the_next(trip, post, let) -> None:
    parcel = trip.book()
    old = let(parcel)
    trip.clock.advance(timedelta(minutes=1))
    post.correct_phone(parcel, "0722999111")
    trip.at_point(parcel)
    post.work()
    post.clear()
    code = trip.road.code(parcel, "handover")
    taken = TakenBy(who=NAMED, named_since_ms=old)
    assert trip.shop.enter(parcel, code, "9111", taken_by=taken).outcome == "ACCEPTED"
    trip.shop.sync()
    post.work()
    assert post.to(BUYER) == []
    [text] = post.to("9111")
    assert "Mary" not in text


def test_nothing_is_said_when_nobody_else_came_or_nobody_was_asked(trip, post, waiting) -> None:
    trip.shop.enter(waiting, trip.road.code(waiting, "handover"))
    assert trip.shop.sync()[-1] == APPLIED
    post.work()
    assert post.to(BUYER) == []


def test_a_record_from_a_shop_without_network_says_when_it_was(
    trip, post, waiting, let, took
) -> None:
    since = let(waiting)
    code = trip.road.code(waiting, "handover")
    taken = TakenBy(who=NAMED, named_since_ms=since)
    trip.shop.enter(waiting, code, taken_by=taken)
    trip.clock.advance(timedelta(hours=3))
    assert trip.shop.sync()[-1] == APPLIED
    post.work()
    [text] = post.to(BUYER)
    assert "Mary Wanjiku collected parcel" in text
    assert "12:10" in text


def test_the_name_is_kept_in_no_message_record_or_list(trip, waiting, let, took, query) -> None:
    took(waiting, NAMED, let(waiting))
    trip.sign_staff_in()
    listed = trip.market.operations.get("/messages")
    assert "taken_by_another" in listed.text
    assert "Wanjiku" not in without_random(listed.text)
    kept = str(query("SELECT fields, text FROM message")) + str(
        query("SELECT raw FROM device_event")
    )
    kept += str(query("SELECT payload FROM outbox"))
    assert "Wanjiku" not in kept


@pytest.mark.parametrize(
    "taken",
    [
        {"who": NAMED, "named_since_ms": None, "id_seen": None},
        {"who": NAMED, "named_since_ms": None},
        {"who": OTHER, "named_since_ms": 1, "id_seen": None},
        {"who": "RECIPIENT", "named_since_ms": 1, "id_seen": None},
        {"who": "RECIPIENT", "named_since_ms": None},
        {"who": "MARY", "named_since_ms": None, "id_seen": None},
        {"who": OTHER},
        {"who": OTHER, "named_since_ms": None, "id_seen": "29384756"},
        {"who": OTHER, "named_since_ms": None, "id_seen": 1},
        {"who": OTHER, "named_since_ms": None, "id_seen": True, "id_kind": "PASSPORT"},
        {"who": OTHER, "named_since_ms": None, "id_seen": True, "name": "Mary Wanjiku"},
    ],
)
def test_what_is_not_understood_is_set_aside_and_no_name_can_be_sent(taken) -> None:
    movement = {
        "parcel_id": "5a0c5a43-6c1a-4f0e-9c55-0d1f3b1d2c01",
        "leg_id": None,
        "from_holder": {"kind": "LOCATION", "id": "5a0c5a43-6c1a-4f0e-9c55-0d1f3b1d2c02"},
        "to_holder": {"kind": "RECIPIENT", "id": "5a0c5a43-6c1a-4f0e-9c55-0d1f3b1d2c01"},
        "handover_id": "5a0c5a43-6c1a-4f0e-9c55-0d1f3b1d2c03",
        "grant_id": None,
        "position_hash": None,
        "distance_to_place_m": None,
        "evidence_refs": [],
    }
    assert read_payload("HANDOVER", movement, 1) is not None
    assert read_payload("HANDOVER", {**movement, "taken_by": None}, 1) is not None
    assert read_payload("HANDOVER", {**movement, "taken_by": taken}, 1) is None
    assert read_payload("TRANSFER", {**movement, "taken_by": None}, 1) is None


@pytest.mark.parametrize(
    "where",
    [
        {"position": None},
        {"position": {"lat_e7": -12_863_890, "lon_e7": 368_172_230, "accuracy_m": 9}},
        {"position_hash": None},
        {"position_hash": "a" * 64},
    ],
)
def test_a_phone_that_does_not_know_the_question_still_hands_over(
    trip, post, waiting, where
) -> None:
    """The last release signs the position itself, the one after it a hash of it."""
    trip.shop.fetch()
    [grant] = [one for one in trip.shop.armed if one.parcel_id == waiting]
    sent = {
        "parcel_id": waiting,
        "leg_id": grant.leg_id,
        "from_holder": grant.from_holder.to_wire(),
        "to_holder": grant.to_holder.to_wire(),
        "handover_id": grant.handover_id,
        "grant_id": grant.grant_id,
        "distance_to_place_m": None,
        "evidence_refs": [],
        **where,
    }
    trip.shop.device.record_unchecked("HANDOVER", sent)
    assert trip.shop.sync()[-1] == APPLIED
    assert trip.road.status(waiting) == "DELIVERED"
    post.work()
    assert post.to(BUYER) == []


def test_a_phone_is_told_that_this_server_reads_it(trip, waiting) -> None:
    assert {"HANDOVER.taken_by", "HANDOVER.id_seen"} <= set(ACCEPTS)
    assert done(trip.seller.get(f"/parcels/{waiting}"))["status"] == "AT_POINT"
