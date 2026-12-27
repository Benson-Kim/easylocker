"""A rider gives parcels to a colleague, who agrees to exactly those with one code."""

from datetime import timedelta

import pytest
from devdb.identity import done, refusal

APPLIED = ("APPLIED", None)


@pytest.fixture
def colleague(trip):
    return trip.road.rider()


def carried(trip, count=2):
    return [trip.collected(trip.book()) for _ in range(count)]


def code_for(trip, colleague):
    trip.road.work()
    [message] = [
        item
        for item in trip.road.inbox.messages
        if item.purpose.value == "transfer" and str(item.holder.id) == colleague.holder.id
    ][-1:]
    return message


def holder(trip, parcel, query):
    [(kind, rider)] = query(
        f"SELECT holder_kind, holder_id::text FROM parcel WHERE id = '{parcel}'"  # noqa: S608
    )
    return kind, rider


def test_one_code_hands_on_all_of_them_and_works_offline(trip, colleague, query) -> None:
    parcels = carried(trip)
    answer = done(trip.rider.hand_on(colleague, *parcels))
    assert (answer["colleague_name"], answer["parcels"]) == ("New Person", 2)
    message = code_for(trip, colleague)
    assert message.parcels == 2
    assert len([m for m in trip.road.inbox.messages if m.purpose.value == "transfer"]) == 1

    trip.rider.fetch()
    trip.rider.has_network = False
    for parcel in parcels:
        trip.rider.enter(parcel, message.code.reveal())
    trip.rider.has_network = True
    assert trip.rider.sync() == [APPLIED, APPLIED]

    for parcel in parcels:
        assert holder(trip, parcel, query) == ("RIDER", colleague.holder.id)
        assert trip.road.status(parcel) == "IN_TRANSIT"


def test_the_colleague_goes_on_with_it_like_any_rider(trip, colleague) -> None:
    [parcel] = carried(trip, 1)
    done(trip.rider.hand_on(colleague, parcel))
    code = code_for(trip, colleague).code.reveal()
    trip.rider.fetch()
    trip.rider.enter(parcel, code)
    trip.rider.sync()
    trip.hub_desk.take(parcel, colleague.holder)
    assert trip.hub_desk.sync() == [APPLIED]
    assert trip.road.status(parcel) == "AT_HUB"


def test_a_parcel_the_colleague_did_not_agree_to_cannot_be_passed_on(trip, colleague) -> None:
    given, kept = carried(trip)
    done(trip.rider.hand_on(colleague, given))
    code = code_for(trip, colleague).code.reveal()
    trip.rider.fetch()
    with pytest.raises(ValueError, match="not enough values"):
        trip.rider.enter(kept, code)


def test_without_the_code_nothing_moves(trip, colleague, query) -> None:
    [parcel] = carried(trip, 1)
    trip.rider.give(parcel, colleague.holder)
    assert trip.rider.sync() == [("CONFLICT", "BAD_GRANT")]
    assert holder(trip, parcel, query) == ("RIDER", trip.rider.holder.id)


def test_asking_again_ends_the_code_from_before(trip, colleague) -> None:
    first, second = carried(trip)
    done(trip.rider.hand_on(colleague, first, second))
    old = code_for(trip, colleague).code.reveal()
    done(trip.rider.hand_on(colleague, first))
    new = code_for(trip, colleague).code.reveal()
    trip.rider.fetch()
    assert old != new
    assert trip.rider.enter(first, old).outcome == "WRONG_CODE"
    assert trip.rider.enter(first, new).outcome == "ACCEPTED"


def test_the_code_does_not_work_for_days(trip, colleague, query) -> None:
    [parcel] = carried(trip, 1)
    done(trip.rider.hand_on(colleague, parcel))
    code = code_for(trip, colleague).code.reveal()
    trip.rider.fetch()
    trip.clock.advance(timedelta(hours=3))
    assert trip.rider.enter(parcel, code).outcome == "EXPIRED"


def test_only_a_colleague_and_only_what_the_rider_has(trip, colleague) -> None:
    [parcel] = carried(trip, 1)
    stranger = trip.shop
    assert refusal(trip.rider.hand_on(stranger, parcel)) == (404, "not_a_colleague")
    assert refusal(colleague.hand_on(trip.rider, parcel)) == (404, "not_found")
    assert refusal(trip.rider.hand_on(trip.rider, parcel)) == (409, "own_parcels")
    assert refusal(trip.shop.hand_on(colleague, parcel)) == (404, "not_a_colleague")
    assert refusal(trip.rider.hand_on(colleague, parcel, sign_as="grants")) == (
        401,
        "unauthenticated",
    )
    assert trip.road.inbox.codes(parcel, "transfer") == []


def test_numbers_cannot_be_tried_out(trip) -> None:
    [parcel] = carried(trip, 1)
    trip.market.with_real_limits()
    answers = [trip.rider.hand_on(trip.shop, parcel).status_code for _ in range(11)]
    assert answers == [404] * 10 + [429]
