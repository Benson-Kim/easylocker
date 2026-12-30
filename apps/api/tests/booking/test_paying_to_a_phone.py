"""Pochi la Biashara as the place where buyers pay, and what a counter shows them."""

import json

import pytest
from devdb.identity import done, refusal

from app.features.identity.domain.notices import Notice
from device_sim.requests import request_message

PATH = "/pay-on-delivery/till"
POCHI = {
    "kind": "POCHI",
    "till": "0712 000 999",
    "registered_name": "Mama Njeri Shoes",
    "is_pochi": True,
}
SHOWN = {
    "kind": "POCHI",
    "public_number": None,
    "ends_in": "99",
    "registered_name": "Mama Njeri Shoes",
}


def put(person, version=0, **changes):
    return person.send("PUT", PATH, {"version": version, **POCHI, **changes})


def pay_to(phone, parcel_id, sign_as="pay-to"):
    body = json.dumps({"device_id": phone.id, "parcel_id": parcel_id}).encode()
    signature = phone.device.signing_key.sign(request_message(sign_as, body))
    headers = {"Content-Type": "application/json", "Device-Signature": signature}
    client = phone.road.service.client
    return client.post("/pay-on-delivery/pay-to", content=body, headers=headers)


def test_a_seller_without_a_till_takes_payments_on_a_pochi_number(market, query) -> None:
    owner = market.seller()

    answer = done(put(owner))

    assert (answer["till"], answer["payee"]) == (None, SHOWN)
    assert answer["pay_on_delivery_available"] is True
    assert query("SELECT default_till, pochi_number FROM seller_profile") == [
        (None, "+254712000999")
    ]


def test_everyone_in_charge_hears_of_it_and_no_trail_holds_the_number(market, query) -> None:
    owner = market.seller()
    market.service.join(owner, "seller_admin")
    done(owner.send("PUT", PATH, {"version": 0, "till": "55501"}))
    market.service.deliver_codes()
    market.service.phone.notices.clear()

    done(put(owner, 1))

    market.service.deliver_codes()
    heard = [notice for _, notice in market.service.phone.notices]
    assert heard == [Notice.TILL_CHANGED] * 2
    trail = query(
        "SELECT snapshot FROM audit_entry WHERE action = 'pay_on_delivery.till_set'"
        " ORDER BY subject_version DESC LIMIT 1"
    )
    assert trail == [
        (
            {
                "before_kind": "TILL",
                "before_ends_in": "01",
                "after_kind": "POCHI",
                "after_ends_in": "99",
                "name_changed": True,
            },
        )
    ]
    everywhere = query(
        "SELECT (SELECT count(*) FROM audit_entry WHERE snapshot::text LIKE '%712000999%')"
        " + (SELECT count(*) FROM outbox WHERE payload::text LIKE '%712000999%')"
    )
    assert everywhere == [(0,)]


@pytest.mark.parametrize(
    ("changes", "code"),
    [
        ({"is_pochi": False}, "pochi_not_declared"),
        ({"kind": "TILL"}, "invalid_till"),
        ({"till": "400200"}, "invalid_pochi"),
        ({"registered_name": None}, "invalid_payee_name"),
        ({"registered_name": "Send to 0733 111 222"}, "invalid_payee_name"),
    ],
)
def test_other_accounts_are_refused(market, changes, code) -> None:
    owner = market.seller()
    assert refusal(put(owner, **changes)) == (422, code)
    assert done(owner.get(PATH))["version"] == 0


def test_a_new_name_alone_is_a_change_too(market) -> None:
    owner = market.seller()
    done(put(owner))
    assert done(put(owner, 1, registered_name="Njeri"))["version"] == 2
    assert done(put(owner, 2, registered_name="Njeri"))["version"] == 2


def test_a_parcel_keeps_the_payee_it_was_booked_with(trip) -> None:
    done(put(trip.seller))
    parcel = trip.at_point(trip.book(pay_on_delivery="500.00"))
    done(put(trip.seller, 1, till="0733111222", registered_name="Somebody Else"))

    payment = done(trip.seller.get(f"/pay-on-delivery/{parcel}"))
    assert (payment["payee_till"], payment["payee"]) == (None, SHOWN)

    here = done(pay_to(trip.shop, parcel))
    assert (here["status"], here["amount"]) == ("EXPECTED", "500.00")
    assert here["payee"] == {
        "kind": "POCHI",
        "number": "+254712000999",
        "registered_name": "Mama Njeri Shoes",
    }


def test_only_who_is_about_to_hand_it_over_sees_where_to_pay(trip) -> None:
    done(put(trip.seller))
    on_its_way = trip.at_hub(trip.book(pay_on_delivery="500.00"))
    assert refusal(pay_to(trip.hub_desk, on_its_way)) == (404, "not_found")
    assert refusal(pay_to(trip.shop, on_its_way)) == (404, "not_found")
    parcel = trip.at_point(trip.book(pay_on_delivery="500.00"))
    assert done(pay_to(trip.shop, parcel))["payee"]
    assert refusal(pay_to(trip.hub_desk, parcel)) == (404, "not_found")
    assert refusal(pay_to(trip.shop, parcel, sign_as="grants")) == (401, "unauthenticated")
    trip.road.revoke(trip.shop)
    assert refusal(pay_to(trip.shop, parcel)) == (404, "not_found")


def test_a_counter_shows_no_payee_while_the_seller_looks_for_the_money(trip) -> None:
    done(put(trip.seller))
    parcel = trip.at_point(trip.book(pay_on_delivery="500.00"))
    trip.paid_by_word(parcel, trip.shop)
    claimed = done(pay_to(trip.shop, parcel))
    assert (claimed["status"], claimed["payee"]) == ("CLAIMED_PAID", None)
    trip.answer(parcel, "dispute")
    assert done(pay_to(trip.shop, parcel))["payee"]["number"] == "+254712000999"
    trip.answer(parcel, "confirm")
    assert done(pay_to(trip.shop, parcel))["payee"] is None
