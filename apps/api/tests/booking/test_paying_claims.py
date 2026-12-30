"""What a claim decided goes to a number that the seller gave before, sent by somebody who decided
nothing."""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import timedelta
from decimal import Decimal
from uuid import UUID, uuid4

import pytest
from devdb.daraja import payout_result
from devdb.fixtures import Database
from devdb.identity import done, refusal
from devdb.till import Till

from app.features.payments.ports import PayableClaim

PHONE = "0722000222"
STANDINGS = "SELECT way, standing FROM payout_order ORDER BY created_at, way"
NOTICES = "SELECT count(*) FROM outbox WHERE payload::text LIKE '%payout_number_changed%'"


@pytest.fixture
def till(market) -> Till:
    return Till(market.service)


@pytest.fixture
def seller(market):
    return market.seller()


@pytest.fixture
def finance(market):
    joined = [market.service.join(market.admin, "finance") for _ in range(2)]

    def fresh():
        return [market.service.sign_in_again(person) for person in joined]

    return fresh


@pytest.fixture
def execute(database: Database):
    def run(statement: str) -> None:
        with database.cluster.connect_admin(database.name) as connection:
            connection.execute(statement)

    return run


@pytest.fixture
def lost(till, market, seller):
    """A parcel that was lost, with a claim that others decided at the moment of the call."""
    body = market.to_point(seller, market.place())
    parcel = done(seller.send("POST", "/parcels", body))["id"]

    def new(goods: str = "2500.00", price: str | None = None) -> UUID:
        if price:
            till.ask(seller, parcel)
            till.work()
            till.pass_time(3)
        claim_id = uuid4()
        till.claims.open[claim_id] = PayableClaim(
            claim_id,
            UUID(parcel),
            UUID(seller.organisation_id),
            "KES",
            {"goods": Decimal(goods), **({"price": Decimal(price)} if price else {})},
            frozenset(),
            till.service.clock.now(),
        )
        return claim_id

    return new


def set_number(market, seller, phone: str = PHONE, version: int = 0):
    person = market.service.sign_in_again(seller)
    body = {"phone": phone, "registered_name": "Wanjiku Kamau", "version": version}
    return person.send("PUT", "/payout-number", body)


def wait(till, days: int = 8) -> None:
    till.service.clock.advance(timedelta(days=days))


def pay(person, claim: UUID, part: str = "goods"):
    return person.send("POST", f"/finance/claims/{claim}/payouts", {"part": part})


def test_a_number_is_set_kept_and_told_to_every_administrator(till, market, seller, query) -> None:
    first = done(set_number(market, seller))
    assert (first["version"], first["current"]["phone_ends_in"]) == (1, "22")
    assert query(NOTICES) == [(1,)]
    done(set_number(market, seller, version=1))
    assert query(NOTICES) == [(1,)]
    second = done(set_number(market, seller, "0733000333", 1))
    assert (second["version"], second["current"]["phone_ends_in"]) == (2, "33")
    assert [one["phone_ends_in"] for one in second["before"]] == ["22"]
    assert second["before"][0]["ended_at"] is not None
    assert "722000222" not in f"{first}{second}"
    stale = set_number(market, seller, "0744000444", 1)
    assert stale.status_code == 409
    assert query("SELECT count(*), count(ended_at) FROM payout_number") == [(2, 1)]


def test_an_old_sign_in_or_the_wrong_person_sets_no_number(till, market, seller, finance) -> None:
    body = {"phone": PHONE, "registered_name": "Wanjiku Kamau", "version": 0}
    seller = market.service.sign_in_again(seller)
    till.service.clock.advance(timedelta(minutes=16))
    assert refusal(seller.send("PUT", "/payout-number", body)) == (403, "proof_needed")
    clerk = market.service.join(seller, "seller_staff")
    for person in (clerk, market.operations, finance()[0]):
        assert person.send("PUT", "/payout-number", body).status_code == 403
        assert person.get("/payout-number").status_code == 403


@pytest.mark.parametrize("name", ["", "0722000222", "=HYPERLINK(1)", "Ann 0722 000", "+Ann"])
def test_a_name_is_a_name(market, seller, name) -> None:
    person = market.service.sign_in_again(seller)
    body = {"phone": PHONE, "registered_name": name, "version": 0}
    assert person.send("PUT", "/payout-number", body).status_code == 422


def test_a_claim_is_paid_by_m_pesa_and_hears_of_it(
    till, market, seller, finance, lost, query
) -> None:
    done(set_number(market, seller))
    wait(till)
    claim = lost()
    person, _ = finance()
    asked = done(pay(person, claim))
    assert asked["standing"] == "due"
    assert refusal(pay(person, claim)) == (409, "nothing_to_pay")
    till.work()
    [payout] = till.daraja.payouts
    assert (payout.phone, payout.amount, payout.reference) == ("254722000222", "2500", asked["id"])
    assert till.claims.heard == []
    for _ in range(3):
        till.report(payout_result(payout), "payout")
    assert till.claims.heard == [(claim, "goods", payout.receipt)]
    assert query(STANDINGS) == [("provider", "done")]
    assert refusal(pay(person, claim)) == (409, "nothing_to_pay")
    till.pass_time(26 * 60, step=60)
    assert len(till.daraja.payouts) == 1
    assert query("SELECT count(*) FROM finance_case") == [(0,)]


def test_nobody_who_decided_pays(till, market, seller, finance, lost, query) -> None:
    done(set_number(market, seller))
    wait(till)
    decider, other = finance()
    claim = lost("2500.50")
    first = done(pay(decider, claim))
    [item] = done(decider.get("/finance/payouts"))["items"]
    decided = frozenset({UUID(item["asked_by_id"])})
    till.claims.open[claim] = replace(till.claims.open[claim], deciders=decided)
    for step, body in (("sent", {"receipt": "SENTBYHAND"}), ("decline", {}), ("approve", {})):
        answer = decider.send("POST", f"/finance/payouts/{first['id']}/{step}", body)
        assert refusal(answer) == (403, "other_person_pays")
    done(other.send("POST", f"/finance/payouts/{first['id']}/decline", {}))
    assert refusal(pay(decider, claim)) == (403, "other_person_pays")
    done(pay(other, claim))
    for person in (seller, market.operations, market.service.join(market.admin, "support")):
        assert (
            market.service.sign_in_again(person)
            .send("POST", f"/finance/claims/{claim}/payouts", {"part": "goods"})
            .status_code
            == 403
        )


def test_a_new_number_waits_and_one_newer_than_the_claim_takes_two(
    till, market, seller, finance, lost, query
) -> None:
    claim = lost()
    first, second = finance()
    assert refusal(pay(first, claim)) == (409, "no_payout_number")
    done(set_number(market, seller))
    first, second = finance()
    answer = pay(first, claim)
    assert refusal(answer) == (409, "payout_number_too_new")
    assert answer.json()["error"]["details"]["usable_from"]
    wait(till)
    first, second = finance()
    asked = done(pay(first, claim))
    assert asked["standing"] == "waits_for_second"
    till.work()
    assert till.daraja.payouts == []
    [item] = done(second.get("/finance/payouts"))["items"]
    assert (item["steps"], item["number_is_newer_than_claim"]) == (["approve", "decline"], True)
    path = f"/finance/payouts/{asked['id']}/approve"
    assert refusal(first.send("POST", path, {})) == (403, "same_person")
    done(second.send("POST", path, {}))
    till.work()
    assert len(till.daraja.payouts) == 1


def test_a_claim_opened_again_does_not_make_a_new_number_old(
    till, market, seller, finance, lost
) -> None:
    """A thief of the account changes the number, waits, and has the claim opened again."""
    done(set_number(market, seller))
    wait(till, 30)
    claim = lost()
    done(set_number(market, seller, "0733000333", 1))
    wait(till, 30)
    assert done(pay(finance()[0], claim))["standing"] == "waits_for_second"


def test_an_objection_before_it_leaves_stops_it(till, market, seller, finance, lost, query) -> None:
    done(set_number(market, seller))
    wait(till)
    claim = lost()
    done(pay(finance()[0], claim))
    till.claims.open.clear()
    till.work()
    assert till.daraja.payouts == []
    assert query(STANDINGS) == [("provider", "failed")]


@pytest.mark.parametrize("fate", ["refused", "down", "1", "2040"])
def test_what_m_pesa_refuses_can_be_paid_again(
    till, market, seller, finance, lost, query, fate
) -> None:
    done(set_number(market, seller))
    wait(till)
    claim = lost()
    till.daraja.payout_fates = [fate]
    person, _ = finance()
    done(pay(person, claim))
    till.work()
    if till.daraja.payouts:
        till.report(payout_result(till.daraja.payouts[0]), "payout")
    assert query(STANDINGS) == [("provider", "failed")]
    assert till.claims.heard == []
    done(pay(person, claim))
    till.work()
    till.report(payout_result(till.daraja.payouts[-1]), "payout")
    assert [part for _, part, _ in till.claims.heard] == ["goods"]


def test_a_payout_without_an_answer_is_for_a_person(
    till, market, seller, finance, lost, query
) -> None:
    done(set_number(market, seller))
    wait(till)
    claim = lost()
    till.daraja.payout_fates = ["lost"]
    asked = done(pay(finance()[0], claim))
    till.work()
    till.pass_time(26 * 60, step=20)
    assert len(till.daraja.payouts) == 1
    person, _ = finance()
    [case] = done(person.get("/finance/cases"))["items"]
    assert (case["claim_id"], case["bill_id"]) == (str(claim), None)
    assert case["steps"] == ["look_in_the_portal"]
    assert refusal(pay(person, claim)) == (409, "nothing_to_pay")
    path = f"/finance/payouts/{asked['id']}/sent"
    done(person.send("POST", path, {"receipt": till.daraja.payouts[0].receipt}))
    assert till.claims.heard == [(claim, "goods", till.daraja.payouts[0].receipt)]
    assert done(person.get("/finance/cases"))["items"] == []


@pytest.mark.parametrize("goods", ["2500.50", "9.00"])
def test_what_m_pesa_cannot_send_exactly_a_person_sends(
    till, market, seller, finance, lost, query, goods
) -> None:
    done(set_number(market, seller))
    wait(till)
    claim = lost(goods)
    person, _ = finance()
    asked = done(pay(person, claim))
    [item] = done(person.get("/finance/payouts"))["items"]
    assert (item["way"], item["amount"], item["steps"]) == (
        "by_hand",
        goods,
        ["record", "decline"],
    )
    payee = done(person.get(f"/finance/payouts/{asked['id']}/payee"))
    assert (payee["phone"], payee["registered_name"]) == ("+254722000222", "Wanjiku Kamau")
    assert query("SELECT count(*) FROM audit_entry WHERE action = 'payout.payee_read'") == [(1,)]
    path = f"/finance/payouts/{asked['id']}/sent"
    done(person.send("POST", path, {"receipt": "SENTBYHAND"}))
    assert till.claims.heard == [(claim, "goods", "SENTBYHAND")]


def test_the_price_goes_back_to_the_number_that_paid(
    till, market, seller, finance, lost, execute, query
) -> None:
    """Without a number for payouts, and without the limits of one person."""
    claim = lost("5000.00", price="130.00")
    execute("UPDATE parcel SET status = 'LOST'")
    person, _ = finance()
    done(pay(person, claim, "price"))
    till.work()
    [reversal] = till.daraja.reversals
    till.report(till.daraja.reversal_result(), "refund")
    till.work()
    assert till.claims.heard == [(claim, "price", reversal.receipt)]
    assert query(STANDINGS) == []
    assert refusal(pay(person, claim, "price")) == (409, "nothing_to_pay")


def test_two_people_at_once_pay_a_claim_once(till, market, seller, finance, lost, query) -> None:
    done(set_number(market, seller))
    wait(till)
    claim = lost()
    people = finance()
    with ThreadPoolExecutor(4) as pool:
        codes = sorted(pool.map(lambda one: pay(one, claim).status_code, people * 2))
    assert codes == [201, 409, 409, 409]
    till.work()
    assert len(till.daraja.payouts) == 1


def test_a_payout_by_hand_is_looked_at_and_is_on_no_statement(
    till, market, seller, finance, lost, query
) -> None:
    till.sweep()
    done(set_number(market, seller))
    wait(till)
    till.sweep()
    while till.match():
        pass
    claim = lost("9.00")
    person, _ = finance()
    asked = done(pay(person, claim))
    done(person.send("POST", f"/finance/payouts/{asked['id']}/sent", {"receipt": "SENTBYHAND"}))
    for _ in range(14):
        till.service.clock.advance(timedelta(hours=2))
        till.sweep()
    while till.match():
        pass
    person, other = finance()
    [found] = done(person.get("/finance/differences?kind=payout_by_hand"))["items"]
    assert (found["receipt"], found["payout_id"]) == ("SENTBYHAND", asked["id"])
    path = f"/finance/differences/{found['id']}/finding"
    assert refusal(person.send("POST", path, {"finding": "explained"})) == (403, "same_person")
    done(other.send("POST", path, {"finding": "explained"}))
    seller = market.service.sign_in_again(seller)
    month = f"{till.service.clock.now():%Y-%m}"
    assert done(seller.get(f"/fee-statements/{month}"))["given_back"] == "0.00"


def test_no_log_or_audit_holds_the_number(
    till, market, seller, finance, lost, query, caplog
) -> None:
    caplog.clear()
    done(set_number(market, seller))
    wait(till)
    done(pay(finance()[0], lost()))
    till.work()
    till.report(payout_result(till.daraja.payouts[0]), "payout")
    told = "\n".join(f"{one.getMessage()} {one.__dict__}" for one in caplog.records)
    kept = query("SELECT string_agg(snapshot::text, ' ') FROM audit_entry")[0][0]
    sent = query("SELECT string_agg(payload::text, ' ') FROM outbox")[0][0]
    for secret in ("722000222", "Wanjiku", "MAMA MBOGA", "a-credential"):
        assert secret not in told
        assert secret not in kept
        assert secret not in sent
