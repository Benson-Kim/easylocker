"""The goods went back, and the recipient's money may be with the seller. We never touch that money.
We keep the matter in a list until a person asked both sides how it ended."""

from datetime import timedelta

import pytest
from devdb.identity import done, refusal

TO_SETTLE = "/pay-on-delivery?to_settle=true"
WITH_SUPPORT = f"{TO_SETTLE}&with_support=true"


@pytest.fixture
def trip(trip):
    trip.price_ways_back()
    trip.take_pay_on_delivery()
    return trip


def listed(person, path=TO_SETTLE) -> list[str]:
    return [item["parcel_id"] for item in done(person.get(path))["items"]]


def stuck_at_hub(trip) -> str:
    """The shop it was going to has begun to close."""
    parcel = trip.at_hub(trip.book(pay_on_delivery="500"))
    trip.close(trip.point)
    return parcel


def settle(person, trip, parcel, how="PAID_BACK", note="Achieng said it came, by phone"):
    return trip.answer(parcel, "settle", person, settlement=how, note=note)


def test_a_seller_who_was_paid_takes_the_goods_back_only_with_a_promise(trip) -> None:
    parcel = stuck_at_hub(trip)
    done(trip.answer(parcel, "confirm"))

    refused = trip.ask_back(parcel)

    assert refusal(refused) == (409, "pay_back_first")
    assert refused.json()["error"]["details"] == {"owed": {"amount": "500.00", "currency": "KES"}}
    done(trip.ask_back(parcel, will_pay_back=True))


def test_goods_and_money_never_both_end_with_the_seller_unseen(trip) -> None:
    parcel = stuck_at_hub(trip)
    done(trip.answer(parcel, "confirm"))
    done(trip.ask_back(parcel, will_pay_back=True))
    support = trip.support()
    assert listed(support) == []

    trip.back_from_hub(parcel)
    assert trip.chase() == 1

    assert listed(trip.seller) == listed(trip.seller, "/pay-on-delivery") == [parcel]
    assert (listed(support), listed(support, WITH_SUPPORT)) == ([parcel], [])
    trip.clock.advance(timedelta(hours=24))
    assert (trip.chase(), trip.chase()) == (1, 0)
    support = trip.market.service.sign_in_again(support)
    assert listed(support, WITH_SUPPORT) == [parcel]
    done(settle(support, trip, parcel))
    assert listed(support) == listed(trip.seller, "/pay-on-delivery") == []
    kept = done(trip.seller.get(f"/pay-on-delivery/{parcel}"))
    assert (kept["status"], kept["settlement"]) == ("CONFIRMED", "PAID_BACK")


def test_a_seller_who_stays_silent_gains_nothing(trip) -> None:
    parcel = stuck_at_hub(trip)
    trip.paid_by_word(parcel, trip.hub_desk)

    assert refusal(trip.ask_back(parcel, will_pay_back=True)) == (409, "answer_payment_first")

    done(trip.answer(parcel, "dispute"))
    done(trip.ask_back(parcel))
    trip.back_from_hub(parcel)
    trip.chase()
    [open_matter] = done(trip.support().get(TO_SETTLE))["items"]
    assert (open_matter["parcel_id"], open_matter["status"]) == (parcel, "DISPUTED")


def test_a_payment_waived_to_get_rid_of_a_claim_stays_open_too(trip) -> None:
    parcel = stuck_at_hub(trip)
    trip.paid_by_word(parcel, trip.hub_desk)
    done(trip.answer(parcel, "waive", reason="AGREED_WITH_RECIPIENT"))
    done(trip.ask_back(parcel))
    trip.back_from_hub(parcel)
    trip.chase()

    assert listed(trip.support()) == [parcel]


def test_money_that_came_another_way_needs_the_promise_as_well(trip) -> None:
    parcel = stuck_at_hub(trip)
    done(trip.answer(parcel, "waive", reason="PAID_ANOTHER_WAY"))

    assert refusal(trip.ask_back(parcel)) == (409, "pay_back_first")


def test_cancelling_after_the_money_came_is_no_way_round_it(trip) -> None:
    parcel = trip.book(pay_on_delivery="500")
    done(trip.answer(parcel, "confirm"))
    body = {"version": trip.road.parcel(parcel)["version"], "reason": "SOLD_ELSEWHERE"}

    assert refusal(trip.seller.send("POST", f"/parcels/{parcel}/cancel", body)) == (
        409,
        "pay_back_first",
    )
    done(trip.seller.send("POST", f"/parcels/{parcel}/cancel", {**body, "will_pay_back": True}))
    trip.chase()
    assert listed(trip.support()) == [parcel]


def test_a_parcel_that_was_never_paid_leaves_nothing_open(trip) -> None:
    parcel = stuck_at_hub(trip)
    done(trip.ask_back(parcel))
    trip.back_from_hub(parcel)

    assert trip.chase() == 0
    assert listed(trip.support()) == listed(trip.seller, "/pay-on-delivery") == []


def test_the_sellers_word_that_they_paid_back_closes_nothing(trip) -> None:
    parcel = stuck_at_hub(trip)
    done(trip.answer(parcel, "confirm"))
    assert refusal(trip.answer(parcel, "repaid")) == (409, "nothing_to_settle")
    done(trip.ask_back(parcel, will_pay_back=True))
    trip.back_from_hub(parcel)

    said = done(trip.answer(parcel, "repaid"))

    assert said["repaid_at"] is not None
    assert said["settled_at"] is None
    assert refusal(trip.answer(parcel, "repaid")) == (409, "already_said")
    assert listed(trip.support()) == [parcel]


def test_only_support_settles_and_says_who_told_them(trip) -> None:
    parcel = stuck_at_hub(trip)
    done(trip.answer(parcel, "confirm"))
    support = trip.support()
    assert refusal(settle(support, trip, parcel)) == (409, "nothing_to_settle")
    done(trip.ask_back(parcel, will_pay_back=True))
    trip.back_from_hub(parcel)

    for person in (trip.seller, trip.market.operations):
        assert settle(person, trip, parcel).status_code == 403
    assert refusal(settle(support, trip, parcel, note="  "))[1] == "validation_failed"
    done(settle(support, trip, parcel, "NOT_RECOVERED", "The seller does not pick up"))
    assert refusal(settle(support, trip, parcel)) == (409, "already_settled")
    assert refusal(trip.answer(parcel, "repaid")) == (409, "already_settled")


def test_what_people_typed_and_the_phone_stay_out_of_the_audit_trail(trip, query) -> None:
    parcel = stuck_at_hub(trip)
    done(trip.answer(parcel, "confirm"))
    done(trip.ask_back(parcel, will_pay_back=True))
    trip.back_from_hub(parcel)
    done(settle(trip.support(), trip, parcel, note="Called Achieng on 0712345678"))

    kept = str(query("SELECT snapshot FROM audit_entry")) + str(query("SELECT payload FROM outbox"))
    assert "712345678" not in kept
