"""The till a seller's buyers pay to: who may set it, and who hears of it."""

from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier
from uuid import uuid4

import pytest
from devdb.identity import GOOD_PASSWORD, Person, done, refusal
from devdb.written import without_random

from app.features.identity.domain.notices import Notice

PATH = "/pay-on-delivery/till"


def put(person, till="55501", version=0, **options):
    return person.send("PUT", PATH, {"version": version, "till": till}, **options)


def notices(market):
    market.service.deliver_codes()
    found = [
        phone for phone, notice in market.service.phone.notices if notice is Notice.TILL_CHANGED
    ]
    market.service.phone.notices.clear()
    return sorted(found)


def test_an_administrator_sets_and_changes_the_till_and_everyone_in_charge_hears(
    market, query
) -> None:
    owner = market.seller()
    partner = market.service.join(owner, "seller_admin")
    clerk = market.service.join(owner, "seller_staff")
    before = done(owner.get(PATH))
    assert (before["version"], before["till"]) == (0, None)
    assert before["pay_on_delivery_available"] is False

    first = done(put(owner, "555 01"))
    assert (first["version"], first["till"]) == (1, "55501")
    assert first["pay_on_delivery_available"] is True
    assert notices(market) == sorted([owner.phone, partner.phone])

    changed = done(put(partner, "55502", version=1))
    assert (changed["version"], changed["till"]) == (2, "55502")
    assert notices(market) == sorted([owner.phone, partner.phone])
    assert done(clerk.get(PATH))["till"] == "55502"
    trail = query(
        "SELECT actor_id::text, snapshot FROM audit_entry"
        " WHERE action = 'pay_on_delivery.till_set' ORDER BY subject_version"
    )
    assert [snapshot for _, snapshot in trail] == [
        {
            "before_kind": None,
            "before_ends_in": None,
            "after_kind": "TILL",
            "after_ends_in": "01",
            "name_changed": False,
        },
        {
            "before_kind": "TILL",
            "before_ends_in": "01",
            "after_kind": "TILL",
            "after_ends_in": "02",
            "name_changed": False,
        },
    ]
    assert trail[1][0] == partner.session()["person"]["id"]


def test_the_same_number_again_changes_nothing_and_tells_nobody(market) -> None:
    owner = market.seller()
    done(put(owner))
    notices(market)

    assert done(put(owner, version=1))["version"] == 1
    assert notices(market) == []


def test_an_old_sign_in_is_not_enough(market, query) -> None:
    owner = market.seller()
    market.service.clock.advance(timedelta(minutes=15))

    assert refusal(put(owner)) == (403, "proof_needed")
    assert query("SELECT count(*) FROM seller_profile") == [(0,)]
    assert notices(market) == []

    assert put(market.service.sign_in_again(owner)).status_code == 200


def test_a_fresh_sign_in_with_a_password_is_proof_too(market) -> None:
    owner = market.seller()
    email = market.service.set_password(owner.phone)
    token = done(market.service.try_password(email, GOOD_PASSWORD))["token"]
    signed_in = Person(market.service, owner.phone, token).act_for(owner.organisation_id)

    assert put(signed_in).status_code == 200


def test_only_the_sellers_own_administrators_may_change_it(market) -> None:
    owner, rival = market.seller(), market.seller("Duka la Pili")
    clerk = market.service.join(owner, "seller_staff")
    done(put(owner))

    assert refusal(put(clerk, "55502", version=1)) == (403, "missing_permission")
    assert refusal(put(market.operations, "55502", version=1)) == (403, "forbidden")
    assert refusal(put(market.admin, "55502", version=1)) == (403, "forbidden")
    assert done(rival.get(PATH))["till"] is None
    done(put(rival, "55509"))
    assert done(owner.get(PATH))["till"] == "55501"


@pytest.mark.parametrize("typed", ["0712000999", "5550", "pay here"])
def test_what_does_not_look_like_a_till_is_refused(market, typed) -> None:
    assert refusal(put(market.seller(), typed)) == (422, "invalid_till")


def test_a_stale_change_is_refused_and_shows_the_till_as_it_is(market) -> None:
    owner = market.seller()
    done(put(owner))

    stale = put(owner, "55502", version=0)

    assert refusal(stale) == (409, "stale_version")
    assert stale.json()["error"]["clash"]["values"]["till"] == "55501"


def test_two_first_tills_at_once_leave_one(market, query) -> None:
    owner = market.seller()
    partner = market.service.join(owner, "seller_admin")
    together = Barrier(2)

    def send(sent):
        together.wait()
        return put(*sent).status_code

    with ThreadPoolExecutor(2) as pool:
        answers = sorted(pool.map(send, [(owner, "55501"), (partner, "55502")]))

    assert answers == [200, 409]
    assert query("SELECT count(*) FROM seller_profile") == [(1,)]


def test_a_repeated_change_is_made_once_and_its_number_is_not_kept_with_the_answer(
    market, query
) -> None:
    owner, key = market.seller(), uuid4().hex
    first = put(owner, key=key)
    again = put(owner, key=key)

    assert (first.json(), again.headers["Idempotency-Replayed"]) == (again.json(), "true")
    assert len(notices(market)) == 1
    kept = query(f"SELECT response::text FROM idempotency_record WHERE key = '{key}'")  # noqa: S608
    assert "55501" not in without_random(kept[0][0])
