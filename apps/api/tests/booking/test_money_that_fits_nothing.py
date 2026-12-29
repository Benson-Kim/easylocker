"""Money that came in without a word, or with the wrong one, and what finance does with it."""

from datetime import timedelta

import pytest
from devdb.daraja import Fate, callback, confirmation
from devdb.identity import done, refusal
from devdb.till import Till

PRICE = "130.00"
STATUS = "SELECT status FROM parcel ORDER BY created_at, id"
RECEIVED = "SELECT payment_id IS NOT NULL, listed_at IS NOT NULL FROM received_money"


@pytest.fixture
def till(market) -> Till:
    return Till(market.service)


@pytest.fixture
def seller(market):
    return market.seller()


@pytest.fixture
def shop(market) -> str:
    return market.place()


@pytest.fixture
def finance(market):
    return market.service.join(market.admin, "finance")


@pytest.fixture
def unpaid(till, market, seller, shop):
    """A bill whose prompt was cancelled, so that it waits for money by hand."""

    def new() -> dict:
        body = market.to_point(seller, shop)
        parcel = done(seller.send("POST", "/parcels", body))["id"]
        till.daraja.fates = [Fate(ends="1032")]
        bill = done(till.ask(seller, parcel))
        till.work()
        till.service.clock.advance(timedelta(seconds=11))
        till.report(till.daraja.callback())
        till.work()
        shown = till.bill(seller, bill["id"])
        assert shown["state"] == "not_paid"
        return shown

    return new


def nobodys(person) -> list[dict]:
    return done(person.get("/finance/received"))["items"]


def cases(person) -> list[dict]:
    return done(person.get("/finance/cases"))["items"]


def test_a_payment_by_hand_whose_word_was_lost_is_found_in_the_list(
    till, seller, unpaid, finance, query
) -> None:
    bill = unpaid()
    till.daraja.pay_by_hand(bill["by_hand"]["account"], PRICE)
    till.service.clock.advance(timedelta(minutes=1))
    till.sweep()
    assert till.bill(seller, bill["id"])["state"] == "paid"
    assert query(STATUS) == [("READY",)]
    assert query(RECEIVED) == [(True, True)]
    assert nobodys(finance) == []


def test_every_sweep_reads_some_of_it_again_and_changes_nothing(
    till, seller, unpaid, finance, query
) -> None:
    bill = unpaid()
    told = till.daraja.pay_by_hand(bill["by_hand"]["account"], PRICE)
    till.report(told, "transfer")
    for _ in range(4):
        till.service.clock.advance(timedelta(minutes=11))
        till.sweep()
        till.report(told, "transfer")
        till.work()
    assert query("SELECT status, count(*) FROM payment GROUP BY status ORDER BY 1") == [
        ("cancelled", 1),
        ("paid", 1),
    ]
    assert query(RECEIVED) == [(True, True)]
    assert cases(finance) == []
    assert query("SELECT count(*) FROM provider_sweep WHERE finished_at IS NOT NULL") == [(4,)]


def test_a_late_line_is_not_missed_and_two_workers_sweep_once(till, unpaid, query) -> None:
    bill = unpaid()
    till.sweep()
    till.sweep()
    assert query("SELECT count(*) FROM provider_sweep") == [(1,)]
    moment = till.service.clock.now()
    till.daraja.pay_by_hand(bill["by_hand"]["account"], PRICE, is_listed=False)
    till.service.clock.advance(timedelta(minutes=50))
    till.sweep()
    till.daraja.pay_by_hand(bill["by_hand"]["account"], PRICE)
    till.daraja.by_hand[-1].at = moment
    till.service.clock.advance(timedelta(minutes=50))
    till.sweep()
    assert query(STATUS) == [("READY",)]


def test_a_list_that_cannot_be_read_is_read_from_the_same_place_later(
    till, unpaid, market, finance, query
) -> None:
    bill = unpaid()
    till.sweep()
    till.daraja.pay_by_hand(bill["by_hand"]["account"], PRICE)
    till.daraja.list_is_down = True
    for _ in range(30):
        till.service.clock.advance(timedelta(minutes=30))
        till.sweep()
    assert query(STATUS) == [("BOOKED",)]
    till.daraja.list_is_down = False
    till.service.clock.advance(timedelta(minutes=30))
    till.sweep()
    assert query(STATUS) == [("READY",)]
    person = market.service.sign_in_again(finance)
    assert done(person.get("/finance/summary"))["list_has_a_gap"] is False


def test_a_gap_in_the_list_is_said(till, unpaid, market, finance) -> None:
    unpaid()
    till.sweep()
    till.service.clock.advance(timedelta(hours=72))
    person = market.service.sign_in_again(finance)
    assert done(person.get("/finance/summary"))["list_has_a_gap"] is True
    till.sweep()
    assert done(person.get("/finance/summary"))["list_has_a_gap"] is True


def test_what_names_no_bill_waits_for_a_person_who_gives_it_to_one(
    till, seller, unpaid, finance, query
) -> None:
    bill = unpaid()
    [part] = bill["parcels"]
    till.report(till.daraja.pay_by_hand(part["tracking_number"], PRICE), "transfer")
    till.report(till.daraja.pay_by_hand("MAMA MBOGA", "55.00"), "transfer")
    first, second = sorted(nobodys(finance), key=lambda item: item["typed_account"] == "MAMA MBOGA")
    assert (first["is_listed"], first["meant"]["bill_id"]) == (False, bill["id"])
    assert (second["typed_account"], second["meant"]) == ("MAMA MBOGA", None)
    assign = f"/finance/received/{first['id']}/assign"
    too_early = finance.send("POST", assign, {"bill_id": bill["id"]})
    assert refusal(too_early) == (409, "not_listed_yet")

    till.service.clock.advance(timedelta(minutes=1))
    till.sweep()
    assert [item["is_listed"] for item in nobodys(finance)] == [True, True]
    assert query(STATUS) == [("BOOKED",)]
    wrong = finance.send(
        "POST", f"/finance/received/{second['id']}/assign", {"bill_id": bill["id"]}
    )
    assert refusal(wrong) == (409, "another_amount")
    done(finance.send("POST", assign, {"bill_id": bill["id"]}))
    till.work()
    assert till.bill(seller, bill["id"])["state"] == "paid"
    assert query(STATUS) == [("READY",)]
    again = finance.send("POST", assign, {"bill_id": bill["id"]})
    assert refusal(again)[0] == 409
    assert [item["id"] for item in nobodys(finance)] == [second["id"]]


def test_a_made_up_transfer_can_be_given_to_nobody(till, unpaid, finance) -> None:
    bill = unpaid()
    till.report(confirmation("FORGED0001", "0712345678", PRICE), "transfer")
    till.service.clock.advance(timedelta(minutes=1))
    till.sweep()
    [money] = nobodys(finance)
    path = f"/finance/received/{money['id']}/assign"
    answer = finance.send("POST", path, {"bill_id": bill["id"]})
    assert refusal(answer) == (409, "not_listed_yet")


def test_a_real_receipt_named_for_another_bill_goes_where_its_payer_said(
    till, seller, unpaid, finance, query
) -> None:
    """Somebody who knows the address claims the money of another seller's payment."""
    mine, yours = unpaid(), unpaid()
    till.daraja.pay_by_hand(yours["by_hand"]["account"], PRICE)
    receipt = till.daraja.by_hand[-1].receipt
    till.report(confirmation(receipt, mine["by_hand"]["account"], PRICE), "transfer")
    till.report(callback(till.daraja.prompts[0].reference, "0", "130", receipt))
    till.work()
    till.service.clock.advance(timedelta(minutes=1))
    till.sweep()
    assert till.bill(seller, yours["id"])["state"] == "paid"
    assert till.bill(seller, mine["id"])["state"] != "paid"


def test_a_made_up_payment_by_hand_stops_blocking_the_bill(till, seller, unpaid) -> None:
    bill = unpaid()
    till.report(confirmation("FORGED0001", bill["by_hand"]["account"], PRICE), "transfer")
    till.pass_time(5 * 60, step=10)
    assert till.bill(seller, bill["id"])["state"] == "checking"
    till.pass_time(3 * 60, step=10)
    assert till.bill(seller, bill["id"])["state"] == "not_paid"


def test_finance_asks_again_when_m_pesa_was_silent_for_a_day(
    till, market, seller, shop, finance, query
) -> None:
    parcel = done(seller.send("POST", "/parcels", market.to_point(seller, shop)))["id"]
    till.daraja.query_is_down = till.daraja.list_is_down = True
    till.ask(seller, parcel)
    till.work()
    till.pass_time(80 * 60, step=60)
    finance = market.service.sign_in_again(finance)
    [case] = cases(finance)
    assert (case["reason"], case["is_late"], case["steps"]) == ("unresolved", True, ["ask_again"])
    asked = len(till.daraja.asked)
    till.pass_time(180, step=60)
    assert len(till.daraja.asked) == asked
    till.daraja.query_is_down = till.daraja.list_is_down = False
    done(finance.send("POST", f"/finance/cases/{case['id']}/ask-again", {}))
    till.work()
    assert query(STATUS) == [("READY",)]
    assert cases(finance) == []
    late = finance.send("POST", f"/finance/cases/{case['id']}/ask-again", {})
    assert late.status_code == 404


def test_only_finance_sees_or_settles_and_looking_leaves_a_record(
    till, market, seller, unpaid, finance, query
) -> None:
    bill = unpaid()
    till.report(till.daraja.pay_by_hand("0712345678", PRICE), "transfer")
    [money] = nobodys(finance)
    noted = query("SELECT snapshot::text FROM audit_entry WHERE action = 'received_money.listed'")
    assert money["id"] in noted[0][0]
    assert "0712345678" not in noted[0][0]
    path = f"/finance/received/{money['id']}/assign"
    support = market.service.join(market.admin, "support")
    for person in (seller, support, market.operations):
        assert person.get("/finance/received").status_code == 403
        assert person.get("/finance/cases").status_code == 403
        assert person.send("POST", path, {"bill_id": bill["id"]}).status_code == 403


def test_no_log_holds_what_a_payer_typed_or_a_receipt(till, unpaid, finance, caplog) -> None:
    bill = unpaid()
    caplog.clear()
    till.report(till.daraja.pay_by_hand("0712345678", PRICE), "transfer")
    till.daraja.pay_by_hand(bill["by_hand"]["account"], PRICE)
    till.service.clock.advance(timedelta(minutes=1))
    till.sweep()
    nobodys(finance)
    told = "\n".join(f"{one.getMessage()} {one.__dict__}" for one in caplog.records)
    assert "payments.swept" in told
    for secret in ("0712345678", "712345678", "TLS00", bill["by_hand"]["account"]):
        assert secret not in told


def test_two_payments_by_hand_for_one_bill_are_both_kept_and_one_goes_back(
    till, seller, unpaid, finance, query
) -> None:
    bill = unpaid()
    for _ in range(2):
        till.daraja.pay_by_hand(bill["by_hand"]["account"], PRICE)
    till.service.clock.advance(timedelta(minutes=1))
    till.sweep()
    assert till.bill(seller, bill["id"])["state"] == "paid"
    assert [(case["reason"], case["came"]) for case in cases(finance)] == [("paid_twice", PRICE)]
    assert query("SELECT count(*) FROM payment WHERE status = 'paid'") == [(2,)]


def test_another_amount_by_hand_does_not_pay_and_finance_sees_it(
    till, seller, unpaid, finance, query
) -> None:
    bill = unpaid()
    till.daraja.pay_by_hand(bill["by_hand"]["account"], "100.00")
    till.service.clock.advance(timedelta(minutes=1))
    till.sweep()
    [case] = cases(finance)
    assert (case["reason"], case["asked"], case["came"]) == (
        "amount_not_confirmed",
        PRICE,
        "100.00",
    )
    assert query(STATUS) == [("BOOKED",)]
    refused = finance.send("POST", f"/finance/cases/{case['id']}/accept", {})
    assert refusal(refused) == (409, "another_amount")


def test_a_long_reading_that_fails_does_not_stop_the_short_ones(till, unpaid, query) -> None:
    """Two days of a busy account can be more than can be read at once."""
    bill = unpaid()
    till.sweep()
    till.service.clock.advance(timedelta(hours=7))
    till.daraja.list_is_down = True
    till.sweep()
    till.daraja.list_is_down = False
    till.daraja.pay_by_hand(bill["by_hand"]["account"], PRICE)
    till.service.clock.advance(timedelta(minutes=11))
    till.sweep()
    reach = "SELECT extract(epoch FROM created_at - since) / 3600 FROM provider_sweep ORDER BY 1"
    assert [round(float(hours)) for (hours,) in query(reach)] == [10, 47, 47]
    assert query(STATUS) == [("READY",)]
