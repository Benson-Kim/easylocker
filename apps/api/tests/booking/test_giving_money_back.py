"""Money goes back only to the number that paid, never more than came, and never twice."""

from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from uuid import uuid4

import httpx2
import pytest
from devdb.daraja import Fate, reversal_result
from devdb.fixtures import Database
from devdb.identity import done, refusal
from devdb.till import Till
from psycopg.errors import CheckViolation

PRICE = "130.00"
CANCEL = {"version": 2, "reason": "SOLD_ELSEWHERE"}
ORDERS = "SELECT reason, way, standing FROM refund_order ORDER BY created_at, way DESC"
PAYMENTS = "SELECT direction, status, amount::text FROM payment ORDER BY direction, created_at"
CASES = "SELECT reason, closed_at IS NOT NULL FROM finance_case ORDER BY created_at, reason"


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
def second(market):
    return market.service.join(market.admin, "finance")


@pytest.fixture
def book(market, seller, shop):
    def new() -> str:
        parcel: str = done(seller.send("POST", "/parcels", market.to_point(seller, shop)))["id"]
        return parcel

    return new


@pytest.fixture
def paid(till, seller, book):
    """A bill for that many parcels, paid by one prompt."""

    def new(parcels: int = 1) -> dict:
        bill = done(till.ask(seller, *[book() for _ in range(parcels)]))
        till.work()
        till.pass_time(3)
        shown = till.bill(seller, bill["id"])
        assert shown["state"] == "paid"
        return shown

    return new


@pytest.fixture
def by_hand(till, seller, book):
    """A bill that was paid at the PayBill after its prompt failed."""

    def new(amount: str = PRICE) -> dict:
        till.daraja.fates = [Fate(ends="1032")]
        bill = done(till.ask(seller, book()))
        till.work()
        till.pass_time(3)
        shown = till.bill(seller, bill["id"])
        till.daraja.pay_by_hand(shown["by_hand"]["account"], amount)
        till.service.clock.advance(timedelta(minutes=1))
        till.sweep()
        return shown

    return new


@pytest.fixture
def execute(database: Database):
    """Past the application, as nobody could."""

    def run(statement: str) -> None:
        with database.cluster.connect_admin(database.name) as connection:
            connection.execute(statement)

    return run


def cancel(seller, parcel_id: str) -> None:
    done(seller.send("POST", f"/parcels/{parcel_id}/cancel", CANCEL))


def refunds(person, is_open: bool = True) -> list[dict]:
    return done(person.get(f"/finance/refunds?is_open={str(is_open).lower()}"))["items"]


def the_case(person) -> dict:
    [case] = done(person.get("/finance/cases"))["items"]
    return case


def receipt() -> str:
    return f"REV{uuid4().hex[:7].upper()}"


def record(person, refund: str, number: str | None = None):
    path = f"/finance/refunds/{refund}/returned"
    return person.send("POST", path, {"receipt": number or receipt()})


def test_what_is_cancelled_before_it_travels_goes_back_by_itself(till, seller, paid, query) -> None:
    bill = paid()
    cancel(seller, bill["parcels"][0]["parcel_id"])
    till.work()
    [reversal] = till.daraja.reversals
    assert (reversal.original, reversal.amount) == (till.daraja.prompts[0].receipt, "130")
    [on_its_way] = till.bill(seller, bill["id"])["given_back"]
    assert on_its_way == {"amount": PRICE, "at": None, "receipt": None}

    for _ in range(3):
        assert till.report(till.daraja.reversal_result(), "refund").status_code == 200
    till.work()
    [gone] = till.bill(seller, bill["id"])["given_back"]
    assert (gone["receipt"], gone["at"] is not None) == (reversal.receipt, True)
    assert query(ORDERS) == [("cancelled", "provider", "done")]
    assert query(PAYMENTS) == [("in", "refunded", PRICE), ("out", "paid", PRICE)]
    assert query(CASES) == []
    [told] = till.told.refunds
    assert (str(told.amount), told.phone_ends_in) == (PRICE, "99")
    assert told.parcel_ends_in == (bill["parcels"][0]["tracking_number"][-5:],)
    assert str(told.seller_id) == bill["seller_id"]
    till.pass_time(26 * 60, step=60)
    assert len(till.daraja.reversals) == 1


def test_a_result_that_is_faster_than_the_reply_is_not_lost(till, seller, paid, query) -> None:
    bill = paid()
    cancel(seller, bill["parcels"][0]["parcel_id"])
    ask = till.daraja._reverse

    def faster(body, request):
        reply = ask(body, request)
        till.report(till.daraja.reversal_result(), "refund")
        return reply

    till.daraja._reverse = faster
    till.work()
    assert query(ORDERS) == [("cancelled", "provider", "done")]


@pytest.mark.parametrize("fate", ["refused", "1", "21", "R000002"])
def test_where_m_pesa_refuses_a_person_returns_it(till, seller, paid, finance, query, fate) -> None:
    bill = paid()
    till.daraja.reversal_fates = [fate]
    cancel(seller, bill["parcels"][0]["parcel_id"])
    till.work()
    if till.daraja.reversals:
        till.report(till.daraja.reversal_result(), "refund")
        till.work()
    assert query(ORDERS) == [
        ("cancelled", "provider", "failed"),
        ("cancelled", "by_hand", "due"),
    ]
    [refund] = refunds(finance)
    assert (refund["steps"], refund["amount"], refund["asked_by_id"]) == (["record"], PRICE, None)
    assert refund["paid_receipt"] == till.daraja.prompts[0].receipt
    done(record(finance, refund["id"]))
    assert query(PAYMENTS)[0] == ("in", "refunded", PRICE)
    assert refunds(finance) == []


def test_a_reversal_without_an_answer_is_not_sent_again(
    till, market, seller, paid, finance, query
) -> None:
    bill = paid()
    till.daraja.reversal_fates = ["lost"]
    cancel(seller, bill["parcels"][0]["parcel_id"])
    till.work()
    till.pass_time(10)
    [refund] = refunds(finance)
    assert refund["steps"] == []
    assert refusal(record(finance, refund["id"])) == (409, "provider_returns_it")
    till.pass_time(26 * 60, step=20)
    assert len(till.daraja.reversals) == 1
    finance = market.service.sign_in_again(finance)
    assert the_case(finance)["steps"] == ["look_in_the_portal"]
    [refund] = refunds(finance)
    assert refund["steps"] == ["record"]
    done(record(finance, refund["id"], till.daraja.reversals[0].receipt))
    assert query(CASES) == [("unresolved", True)]
    assert query(PAYMENTS) == [("in", "refunded", PRICE), ("out", "paid", PRICE)]


def test_what_somebody_reversed_in_the_portal_before_is_for_a_person(
    till, seller, paid, finance, query
) -> None:
    bill = paid()
    till.daraja.reversal_fates = ["R000001"]
    cancel(seller, bill["parcels"][0]["parcel_id"])
    till.work()
    till.report(till.daraja.reversal_result(), "refund")
    till.work()
    assert query(ORDERS) == [("cancelled", "provider", "due")]
    assert the_case(finance)["reason"] == "unresolved"


def test_a_made_up_result_changes_nothing(till, seller, paid, query) -> None:
    bill = paid()
    cancel(seller, bill["parcels"][0]["parcel_id"])
    till.work()
    [real] = till.daraja.reversals
    forged = type(real)("7619-1-9", real.original, real.amount, "FORGED0001", "0")
    till.report(reversal_result(forged), "refund")
    till.report(reversal_result(real), "refund", secret="x" * 40)
    till.work()
    assert query(ORDERS) == [("cancelled", "provider", "due")]


def test_one_of_several_goes_back_by_hand_and_the_others_travel(
    till, seller, paid, finance, query
) -> None:
    bill = paid(3)
    first, other, _ = (part["parcel_id"] for part in bill["parcels"])
    cancel(seller, first)
    till.work()
    cancel(seller, other)
    till.work()
    assert till.daraja.reversals == []
    both = refunds(finance)
    assert [(one["amount"], one["paid_amount"]) for one in both] == [(PRICE, "390.00")] * 2
    number = receipt()
    done(record(finance, both[0]["id"], number))
    assert refusal(record(finance, both[1]["id"], number)) == (409, "receipt_of_something_else")
    original = till.daraja.prompts[0].receipt
    assert refusal(record(finance, both[1]["id"], original))[1] == "receipt_of_something_else"
    done(record(finance, both[1]["id"]))
    assert refusal(record(finance, both[1]["id"])) == (409, "already_settled")
    assert query(PAYMENTS)[0] == ("in", "partially_refunded", "390.00")
    assert sorted(query("SELECT status FROM parcel")) == [
        ("CANCELLED",),
        ("CANCELLED",),
        ("READY",),
    ]


def test_a_payment_by_hand_goes_back_by_hand(till, seller, by_hand, finance, query) -> None:
    bill = by_hand()
    assert till.bill(seller, bill["id"])["state"] == "paid"
    cancel(seller, bill["parcels"][0]["parcel_id"])
    till.work()
    [refund] = refunds(finance)
    assert (refund["way"], till.daraja.reversals) == ("by_hand", [])
    assert done(finance.get(f"/finance/refunds/{refund['id']}/payer"))["phone"] is None


def test_without_the_right_to_reverse_every_refund_is_by_hand(
    market, till, seller, paid, finance, query
) -> None:
    bill = paid()
    simple = Till(market.service, can_refund=False)
    cancel(seller, bill["parcels"][0]["parcel_id"])
    simple.work()
    [refund] = refunds(finance)
    assert refund["way"] == "by_hand"
    seen = done(finance.get(f"/finance/refunds/{refund['id']}/payer"))
    assert seen["phone"] == "+254712000999"
    noted = query("SELECT count(*) FROM audit_entry WHERE action = 'refund.payer_read'")
    assert noted == [(1,)]


def test_a_second_payment_goes_back_when_finance_says_so(
    till, seller, by_hand, finance, query
) -> None:
    bill = by_hand()
    till.daraja.pay_by_hand(bill["by_hand"]["account"], PRICE)
    till.service.clock.advance(timedelta(minutes=11))
    till.sweep()
    case = the_case(finance)
    assert (case["reason"], case["steps"]) == ("paid_twice", ["give_back"])
    asked = done(finance.send("POST", f"/finance/cases/{case['id']}/give-back", {}))
    assert asked["standing"] == "due"
    twice = finance.send("POST", f"/finance/cases/{case['id']}/give-back", {})
    assert refusal(twice) == (409, "nothing_to_give_back")
    assert the_case(finance)["steps"] == []
    done(record(finance, asked["id"]))
    assert query(CASES) == [("paid_twice", True)]
    assert till.bill(seller, bill["id"])["state"] == "paid"


def test_another_amount_goes_back_whole(till, seller, by_hand, finance, query) -> None:
    bill = by_hand("100.00")
    case = the_case(finance)
    asked = done(finance.send("POST", f"/finance/cases/{case['id']}/give-back", {}))
    [refund] = refunds(finance)
    assert (refund["amount"], refund["reason"]) == ("100.00", "came_for_nothing")
    done(record(finance, asked["id"]))
    assert query(CASES) == [("amount_not_confirmed", True)]
    assert till.bill(seller, bill["id"])["state"] == "not_paid"
    till.ask(seller, bill["parcels"][0]["parcel_id"])
    till.work()
    till.pass_time(3)
    assert query("SELECT status FROM parcel") == [("READY",)]


def test_above_the_limit_a_second_person_agrees_first(
    till, by_hand, finance, second, query
) -> None:
    by_hand("1500.00")
    case = the_case(finance)
    asked = done(finance.send("POST", f"/finance/cases/{case['id']}/give-back", {}))
    assert asked["standing"] == "waits_for_second"
    path = f"/finance/refunds/{asked['id']}"
    assert refusal(record(finance, asked["id"])) == (409, "second_person_first")
    assert refusal(finance.send("POST", f"{path}/approve", {})) == (403, "same_person")
    done(second.send("POST", f"{path}/approve", {}))
    assert refusal(second.send("POST", f"{path}/decline", {})) == (409, "already_settled")
    done(record(finance, asked["id"]))
    [gone] = refunds(finance, is_open=False)
    assert gone["asked_by_name"]
    assert gone["decided_by_name"]


def test_what_was_declined_can_be_asked_for_again(till, by_hand, finance, second, query) -> None:
    by_hand("1500.00")
    case = the_case(finance)
    path = f"/finance/cases/{case['id']}/give-back"
    asked = done(finance.send("POST", path, {}))
    done(second.send("POST", f"/finance/refunds/{asked['id']}/decline", {}))
    assert the_case(finance)["steps"] == ["give_back"]
    assert done(second.send("POST", path, {}))["standing"] == "waits_for_second"
    assert query(ORDERS) == [
        ("came_for_nothing", "by_hand", "declined"),
        ("came_for_nothing", "by_hand", "waits_for_second"),
    ]


def test_money_without_a_bill_goes_back_only_when_m_pesa_has_it(
    till, seller, by_hand, finance, query
) -> None:
    bill = by_hand("55.00")
    word = till.daraja.pay_by_hand("MAMA MBOGA", PRICE)
    till.report(word, "transfer")
    [money] = done(finance.get("/finance/received"))["items"]
    path = f"/finance/received/{money['id']}/give-back"
    assert refusal(finance.send("POST", path, {})) == (409, "not_listed_yet")
    till.service.clock.advance(timedelta(minutes=11))
    till.sweep()
    asked = done(finance.send("POST", path, {}))
    assert done(finance.get("/finance/received"))["items"] == []
    assert refusal(finance.send("POST", path, {})) == (409, "already_settled")
    assign = f"/finance/received/{money['id']}/assign"
    taken = finance.send("POST", assign, {"bill_id": bill["id"]})
    assert refusal(taken) == (409, "already_settled")
    done(record(finance, asked["id"]))
    assert done(finance.get("/finance/received"))["items"] == []
    ended = query("SELECT typed_account, payment_id FROM received_money WHERE ended_at IS NOT NULL")
    assert ended == [("MAMA MBOGA", None)]


def test_a_failed_service_is_paid_back_up_to_what_was_paid_for_it(
    till, seller, paid, finance, execute, query
) -> None:
    bill = paid(2)
    parcel = bill["parcels"][0]["parcel_id"]
    path = f"/finance/parcels/{parcel}/give-back"
    assert refusal(finance.send("POST", path, {"amount": "10"})) == (409, "cancel_it_first")
    execute("UPDATE parcel SET status = 'IN_TRANSIT'")
    done(finance.send("POST", path, {"amount": "100.00"}))
    too_much = finance.send("POST", path, {"amount": "31.00"})
    assert refusal(too_much) == (409, "more_than_is_left")
    done(finance.send("POST", path, {"amount": "30.00"}))
    assert [one["tracking_number"] for one in refunds(finance)] == [
        bill["parcels"][0]["tracking_number"]
    ] * 2


def test_who_may_do_what(till, market, seller, paid, finance, query) -> None:
    bill = paid(2)
    cancel(seller, bill["parcels"][0]["parcel_id"])
    till.work()
    [refund] = refunds(finance)
    support = market.service.join(market.admin, "support")
    for person in (seller, support, market.operations):
        assert person.get("/finance/refunds").status_code == 403
        assert person.get(f"/finance/refunds/{refund['id']}/payer").status_code == 403
        assert record(person, refund["id"]).status_code == 403
    parcel = bill["parcels"][1]["parcel_id"]
    assert (
        seller.send("POST", f"/finance/parcels/{parcel}/give-back", {"amount": "10"}).status_code
        == 403
    )


def test_many_at_once_give_back_once(till, seller, by_hand, finance, second, query) -> None:
    by_hand("100.00")
    case = the_case(finance)

    def ask(person):
        return person.send("POST", f"/finance/cases/{case['id']}/give-back", {}).status_code

    with ThreadPoolExecutor(6) as pool:
        codes = sorted(pool.map(ask, [finance, second] * 3))
    assert codes == [201, 409, 409, 409, 409, 409]
    assert query("SELECT count(*) FROM payment WHERE direction = 'out'") == [(1,)]


def test_the_database_itself_refuses_too_much_or_another_number(paid, execute, query) -> None:
    paid()
    row = (
        "INSERT INTO payment SELECT (jsonb_populate_record(p, jsonb_build_object("
        "'id', gen_random_uuid(), 'direction', 'out', 'kind', 'refund', 'refund_of_id', p.id,"
        "'idempotency_key', gen_random_uuid()::text, 'status', 'pending', 'prompt_reference', null,"
        " 'confirmed_receipt', null, {changes}))).* FROM payment p WHERE p.direction = 'in'"
    )
    with pytest.raises(CheckViolation, match="more would go back than came"):
        execute(row.format(changes="'amount', 131"))
    with pytest.raises(CheckViolation, match="to the number that paid"):
        execute(row.format(changes="'payer_phone', '+254700000001'"))
    execute(row.format(changes="'amount', 100"))
    with pytest.raises(CheckViolation, match="more would go back than came"):
        execute(row.format(changes="'amount', 31"))


def test_a_refund_waits_until_the_receipt_is_known(till, seller, book, query) -> None:
    """The query for a prompt names no receipt. The list does, and it was down."""
    till.daraja.list_is_down = True
    bill = done(till.ask(seller, book()))
    till.work()
    till.pass_time(3)
    assert till.bill(seller, bill["id"])["state"] == "paid"
    assert query("SELECT confirmed_receipt FROM payment") == [(None,)]
    cancel(seller, bill["parcels"][0]["parcel_id"])
    till.pass_time(30, step=5)
    assert query(ORDERS) == []
    till.daraja.list_is_down = False
    till.sweep()
    till.pass_time(10, step=5)
    assert query(ORDERS) == [("cancelled", "provider", "due")]
    assert [one.original for one in till.daraja.reversals] == [till.daraja.prompts[0].receipt]


def test_no_log_or_audit_holds_a_phone_or_a_receipt(
    till, seller, paid, finance, query, caplog
) -> None:
    bill = paid(2)
    alone = paid()
    caplog.clear()
    for one in (bill, alone):
        cancel(seller, one["parcels"][0]["parcel_id"])
    till.work()
    till.report(till.daraja.reversal_result(), "refund")
    till.work()
    [refund] = refunds(finance)
    done(finance.get(f"/finance/refunds/{refund['id']}/payer"))
    done(record(finance, refund["id"], "RETURNED01"))
    told = "\n".join(f"{one.getMessage()} {one.__dict__}" for one in caplog.records)
    kept = query("SELECT string_agg(snapshot::text, ' ') FROM audit_entry")[0][0]
    sent = query("SELECT string_agg(payload::text, ' ') FROM outbox")[0][0]
    for secret in ("712000999", "RETURNED01", "TLS0", "a-credential", "WANJIKU"):
        assert secret not in told
        assert secret not in kept
        assert secret not in sent


def down(till, times: int):
    """M-Pesa cannot be reached for that many reversals. No request leaves."""
    ask, left = till.daraja.answer, [times]

    def answer(request):
        if request.url.path == "/mpesa/reversal/v1/request" and left[0]:
            left[0] -= 1
            raise httpx2.ConnectError("no route", request=request)
        return ask(request)

    client = httpx2.Client(transport=httpx2.MockTransport(answer))
    till.provider._client = client


@pytest.mark.parametrize("times", [1, 2])
def test_when_m_pesa_was_down_the_system_tries_once_more(
    till, seller, paid, finance, query, times
) -> None:
    bill = paid()
    down(till, times)
    cancel(seller, bill["parcels"][0]["parcel_id"])
    till.work()
    assert query(ORDERS) == [
        ("cancelled", "provider", "failed"),
        ("cancelled", "provider", "due"),
    ]
    till.pass_time(50, step=10)
    assert till.daraja.reversals == []
    till.pass_time(20, step=10)
    assert len(till.daraja.reversals) == 2 - times
    if times == 2:
        assert [one["way"] for one in refunds(finance)] == ["by_hand"]


def test_many_small_refunds_in_a_day_take_a_second_person(
    till, market, seller, paid, finance, second, execute, query
) -> None:
    """Each is below the limit for one payment."""
    market.set("payment.refund_alone_in_a_day", "250.00")
    bills = [paid(), paid(), paid()]
    execute("UPDATE parcel SET status = 'IN_TRANSIT'")
    standings = []
    for bill in bills:
        parcel = bill["parcels"][0]["parcel_id"]
        path = f"/finance/parcels/{parcel}/give-back"
        standings.append(done(finance.send("POST", path, {"amount": "100.00"}))["standing"])
    assert standings == ["due", "due", "waits_for_second"]
    [waiting] = [one for one in refunds(second) if one["standing"] == "waits_for_second"]
    assert waiting["given_before"] == {"count": 2, "total": "200.00"}
    done(second.send("POST", f"/finance/refunds/{waiting['id']}/approve", {}))
    other = bills[0]["parcels"][0]["parcel_id"]
    path = f"/finance/parcels/{other}/give-back"
    assert done(second.send("POST", path, {"amount": "30.00"}))["standing"] == "due"


def test_many_at_once_do_not_slip_under_the_limit_of_a_day(
    till, market, paid, finance, execute
) -> None:
    market.set("payment.refund_alone_in_a_day", "250.00")
    parcels = [paid()["parcels"][0]["parcel_id"] for _ in range(4)]
    execute("UPDATE parcel SET status = 'IN_TRANSIT'")

    def give(parcel: str) -> str:
        path = f"/finance/parcels/{parcel}/give-back"
        return done(finance.send("POST", path, {"amount": "100.00"}))["standing"]

    with ThreadPoolExecutor(4) as pool:
        assert sorted(pool.map(give, parcels)) == ["due", "due", *["waits_for_second"] * 2]
