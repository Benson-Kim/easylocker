"""The seller pays our fee before a parcel travels. M-Pesa loses, repeats, delays and contradicts
itself, and strangers forge what they can."""

import json
import logging
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import timedelta
from ipaddress import ip_network
from uuid import UUID, uuid4

import pytest
from devdb.daraja import Fate, callback, confirmation
from devdb.fixtures import Database
from devdb.identity import done, refusal
from devdb.places import rule
from devdb.till import PAYER, REPORT_SECRET, Till

from app.features.payments.domain.bill import TakenAs
from app.features.payments.queries import is_fee_paid
from app.shared.consumers import Lane
from app.shared.network import ClientAddress
from app.shared.rate_limits import LocalRateLimiter
from worker.delivery import LaneWorker

PRICE = "130.00"
"""For the rider 100, for the shop 20, for us 10."""
STATUS = "SELECT status FROM parcel ORDER BY created_at, id"
PAYMENTS = "SELECT status, method, failed_because FROM payment ORDER BY created_at, id"
CASES = "SELECT reason FROM finance_case ORDER BY created_at, reason"
EVENTS = "SELECT count(*), count(payment_id) FROM payment_event"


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
def book(market, seller, shop):
    def new(person=None) -> str:
        person = person or seller
        parcel: str = done(person.send("POST", "/parcels", market.to_point(person, shop)))["id"]
        return parcel

    return new


def case_of(answer) -> str:
    return answer.json()["error"]["details"]["bill_id"]


def soon(till, seconds: int = 11) -> None:
    till.service.clock.advance(timedelta(seconds=seconds))


def test_a_booking_is_paid_with_one_prompt_and_may_travel(till, seller, book, query) -> None:
    parcel = book()
    waiting = done(seller.get("/fees/due"))
    assert (waiting["count"], waiting["total"]) == (1, PRICE)
    assert waiting["items"][0]["bill"] is None
    asked = done(till.ask(seller, parcel))
    assert (asked["state"], asked["amount"], asked["phone_ends_in"]) == ("asking", PRICE, "99")
    assert asked["by_hand"] is None
    till.work()
    [prompt] = till.daraja.prompts
    assert (prompt.phone, prompt.amount) == ("254712000999", "130")
    assert till.bill(seller, asked["id"])["state"] == "on_the_phone"
    assert query(STATUS) == [("BOOKED",)]

    soon(till)
    assert till.report(till.daraja.callback()).json() == {
        "ResultCode": 0,
        "ResultDesc": "Accepted",
    }
    assert till.bill(seller, asked["id"])["state"] == "checking"
    assert query(STATUS) == [("BOOKED",)]
    till.work()
    paid = till.bill(seller, asked["id"])
    assert (paid["state"], paid["may_ask_again"], paid["by_hand"]) == ("paid", False, None)
    assert query(STATUS) == [("READY",)]
    assert done(seller.get("/fees/due"))["count"] == 0
    assert query(CASES) == []


def test_several_bookings_are_one_payment(till, seller, book, query) -> None:
    parcels = [book() for _ in range(3)]
    asked = done(till.ask(seller, *parcels))
    assert (asked["amount"], len(asked["parcels"])) == ("390.00", 3)
    till.work()
    assert [prompt.amount for prompt in till.daraja.prompts] == ["390"]
    soon(till)
    till.report(till.daraja.callback())
    till.work()
    assert query(STATUS) == [("READY",)] * 3


def test_a_callback_that_never_comes_is_made_up_for_by_asking(till, seller, book, query) -> None:
    bill = done(till.ask(seller, book()))
    till.work()
    till.pass_time(3)
    assert till.bill(seller, bill["id"])["state"] == "paid"
    assert query(STATUS) == [("READY",)]
    assert query("SELECT confirmed_receipt IS NOT NULL FROM payment") == [(True,)]


def test_repeated_callbacks_and_the_second_word_change_nothing(till, seller, book, query) -> None:
    """A paid prompt is told twice by M-Pesa itself: as a prompt, and as money at the PayBill."""
    done(till.ask(seller, book()))
    till.work()
    soon(till)
    for _ in range(3):
        till.report(till.daraja.callback())
        till.report(till.daraja.second_word(), "transfer")
    till.work()
    till.report(till.daraja.callback())
    till.report(till.daraja.second_word(), "transfer")
    till.pass_time(5)
    assert query(PAYMENTS) == [("paid", "mpesa_stk", None)]
    assert query(CASES) == []


def test_the_second_word_alone_is_enough(till, seller, book, query) -> None:
    done(till.ask(seller, book()))
    till.work()
    soon(till)
    till.report(till.daraja.second_word(), "transfer")
    till.work()
    assert query(PAYMENTS) == [("paid", "mpesa_stk", None)]
    assert query(STATUS) == [("READY",)]


@pytest.mark.parametrize(
    ("code", "status", "because"),
    [
        ("1032", "cancelled", "cancelled_by_payer"),
        ("1", "failed", "not_enough_money"),
        ("2001", "failed", "wrong_pin"),
        ("4", "failed", "over_a_limit"),
        ("1037", "expired", "phone_not_reached"),
    ],
)
def test_a_prompt_that_brings_nothing_says_why_and_may_be_sent_again(
    till, seller, book, query, code, status, because
) -> None:
    till.daraja.fates = [Fate(ends=code)]
    bill = done(till.ask(seller, book()))
    till.work()
    soon(till)
    till.report(till.daraja.callback())
    till.pass_time(8)
    ended = till.bill(seller, bill["id"])
    assert (ended["state"], ended["because"], ended["may_ask_again"]) == ("not_paid", because, True)
    assert ended["by_hand"]["paybill"] == "600100"
    assert query(PAYMENTS) == [(status, "mpesa_stk", because)]
    assert query(STATUS) == [("BOOKED",)]

    done(seller.send("POST", f"/fee-bills/{bill['id']}/prompts", {"phone": "0722000111"}))
    till.work()
    till.pass_time(3)
    assert till.bill(seller, bill["id"])["state"] == "paid"
    assert query(STATUS) == [("READY",)]


def test_while_a_prompt_is_out_nobody_is_asked_again(till, seller, book, query) -> None:
    first, second = book(), book()
    bill = done(till.ask(seller, first))
    till.work()
    for answer in (
        till.ask(seller, first),
        till.ask(seller, first, second),
        seller.send("POST", f"/fee-bills/{bill['id']}/prompts", {"phone": PAYER}),
    ):
        assert refusal(answer) == (409, "payment_underway")
        assert case_of(answer) == bill["id"]
    till.work()
    assert len(till.daraja.prompts) == 1


def test_a_double_press_and_many_at_once_ask_once(till, seller, book, query) -> None:
    parcel = book()
    key = "k" * 32
    assert (
        done(till.ask(seller, parcel, key=key))["id"]
        == done(till.ask(seller, parcel, key=key, expected_total=PRICE))["id"]
    )
    other = book()
    with ThreadPoolExecutor(6) as pool:
        codes = list(pool.map(lambda _: till.ask(seller, other).status_code, range(6)))
    assert sorted(codes) == [201, 409, 409, 409, 409, 409]
    till.work()
    assert len(till.daraja.prompts) == 2


def test_a_paid_booking_is_never_charged_again(till, seller, book, query) -> None:
    parcel = book()
    bill = done(till.ask(seller, parcel))
    till.work()
    till.pass_time(3)
    again = seller.send("POST", f"/fee-bills/{bill['id']}/prompts", {"phone": PAYER})
    assert refusal(again) == (409, "already_paid")
    answer = till.ask(seller, parcel)
    assert refusal(answer) == (409, "nothing_due")
    assert answer.json()["error"]["details"]["parcel_ids"] == [parcel]
    till.work()
    assert len(till.daraja.prompts) == 1


@pytest.mark.parametrize("reply", ["lost", "bad gateway"])
def test_when_nobody_knows_whether_the_prompt_left_it_is_not_sent_twice(
    till, seller, book, query, reply
) -> None:
    till.daraja.fates = [Fate(reply=reply)]
    bill = done(till.ask(seller, book()))
    till.work()
    now = till.bill(seller, bill["id"])
    assert (now["state"], now["may_ask_again"]) == ("checking", False)
    assert now["by_hand"]["account"].isdigit()
    till.pass_time(5)
    if reply == "lost":
        assert till.bill(seller, bill["id"])["state"] == "paid"
        assert query(STATUS) == [("READY",)]
        return
    assert till.bill(seller, bill["id"])["state"] == "checking"
    till.pass_time(180, step=10)
    ended = till.bill(seller, bill["id"])
    assert (ended["state"], ended["may_ask_again"]) == ("not_paid", True)
    assert till.daraja.prompts == []


def test_m_pesa_out_of_reach_is_said_at_once_and_blocks_nobody(till, seller, book) -> None:
    till.daraja.is_down = True
    bill = done(till.ask(seller, book()))
    till.work()
    ended = till.bill(seller, bill["id"])
    assert (ended["state"], ended["because"]) == ("not_paid", "provider_down")
    till.daraja.is_down = False
    till.daraja.fates = [Fate(reply="busy")]
    done(seller.send("POST", f"/fee-bills/{bill['id']}/prompts", {"phone": PAYER}))
    till.work()
    assert till.bill(seller, bill["id"])["because"] == "provider_down"


def test_a_prompt_that_waited_too_long_for_a_worker_is_not_sent(till, seller, book) -> None:
    bill = done(till.ask(seller, book()))
    till.service.clock.advance(timedelta(minutes=4))
    till.work()
    assert till.daraja.prompts == []
    assert till.bill(seller, bill["id"])["state"] == "not_paid"


def test_paying_by_hand_with_the_reference(till, seller, book, query) -> None:
    till.daraja.fates = [Fate(ends="1032")]
    bill = done(till.ask(seller, book()))
    till.work()
    soon(till)
    till.report(till.daraja.callback())
    till.work()
    by_hand = till.bill(seller, bill["id"])["by_hand"]
    typed = f"{by_hand['account'][:5]} {by_hand['account'][5:]}"
    told = till.daraja.pay_by_hand(by_hand["account"], by_hand["amount"])
    till.report(told.replace(by_hand["account"].encode(), typed.encode()), "transfer")
    till.work()
    assert till.bill(seller, bill["id"])["state"] == "paid"
    assert query(STATUS) == [("READY",)]
    assert query(PAYMENTS)[1] == ("paid", "mpesa_paybill", None)


def test_paid_by_prompt_and_by_hand_goes_to_finance_once(till, seller, book, query) -> None:
    bill = done(till.ask(seller, book()))
    till.work()
    soon(till)
    till.report(till.daraja.callback())
    till.work()
    [(account,)] = query("SELECT reference FROM fee_bill")
    for _ in range(2):
        till.report(till.daraja.pay_by_hand(account, PRICE), "transfer")
        till.work()
    till.pass_time(3)
    assert till.bill(seller, bill["id"])["state"] == "paid"
    assert [status for status, *_ in query(PAYMENTS)] == ["paid"] * 3
    assert query(CASES) == [("paid_twice",)] * 2


@pytest.mark.parametrize("amount", ["129.00", "1300.00"])
def test_another_amount_is_held_and_a_person_looks(till, seller, book, query, amount) -> None:
    till.daraja.fates = [Fate(ends="1032")]
    bill = done(till.ask(seller, book()))
    till.work()
    soon(till)
    till.report(till.daraja.callback())
    till.work()
    [(account,)] = query("SELECT reference FROM fee_bill")
    till.report(till.daraja.pay_by_hand(account, amount), "transfer")
    till.work()
    assert till.bill(seller, bill["id"])["state"] == "with_finance"
    assert query("SELECT held_amount::text FROM payment WHERE paid_but_unsettled") == [(amount,)]
    assert query(CASES) == [("amount_not_confirmed",)]
    assert query(STATUS) == [("BOOKED",)]
    assert refusal(till.ask(seller, bill["parcels"][0]["parcel_id"])) == (409, "payment_underway")


def test_money_that_names_no_bill_is_kept(till, seller, book, query, caplog) -> None:
    caplog.set_level(logging.DEBUG)
    for typed in ("0712345678", "MAMA MBOGA", "", "1234567890123"):
        assert till.report(till.daraja.pay_by_hand(typed, PRICE), "transfer").status_code == 200
    till.work()
    assert query(EVENTS) == [(4, 0)]
    assert query(PAYMENTS) == []
    assert "0712345678" not in caplog.text
    assert "MAMA MBOGA" not in caplog.text


def test_a_prompt_paid_after_we_gave_it_up_still_pays(till, seller, book, query) -> None:
    till.daraja.fates = [Fate(query_says="1037", is_in_the_list=False)]
    bill = done(till.ask(seller, book()))
    till.work()
    till.pass_time(6)
    assert till.bill(seller, bill["id"])["state"] == "not_paid"
    till.daraja.prompts[0].fate.is_in_the_list = True
    till.report(till.daraja.callback())
    till.work()
    assert till.bill(seller, bill["id"])["state"] == "paid"
    assert query(STATUS) == [("READY",)]
    assert query(CASES) == []


def test_paid_late_and_again_with_a_second_prompt_is_a_case(till, seller, book, query) -> None:
    till.daraja.fates = [Fate(query_says="1037", is_in_the_list=False)]
    bill = done(till.ask(seller, book()))
    till.work()
    till.pass_time(6)
    done(seller.send("POST", f"/fee-bills/{bill['id']}/prompts", {"phone": PAYER}))
    till.work()
    till.pass_time(3)
    assert till.bill(seller, bill["id"])["state"] == "paid"
    till.daraja.prompts[0].fate.is_in_the_list = True
    till.report(till.daraja.callback(till.daraja.prompts[0]))
    till.work()
    assert query(CASES) == [("paid_after_closing",)]
    assert query("SELECT held_amount::text FROM payment WHERE paid_but_unsettled") == [(PRICE,)]


def test_a_no_against_a_receipt_waits_for_the_list(till, seller, book, query) -> None:
    """In the sandbox the query called paid prompts failed."""
    till.daraja.fates = [Fate(query_says="1", is_in_the_list=False)]
    bill = done(till.ask(seller, book()))
    till.work()
    soon(till)
    till.report(till.daraja.callback())
    till.work()
    till.pass_time(20, step=5)
    now = till.bill(seller, bill["id"])
    assert (now["state"], now["may_ask_again"], now["by_hand"]) == ("checking", False, None)
    till.daraja.prompts[0].fate.is_in_the_list = True
    till.pass_time(40, step=5)
    assert till.bill(seller, bill["id"])["state"] == "paid"


def test_what_nobody_can_answer_gets_an_owner_and_a_last_day(till, seller, book, query) -> None:
    till.daraja.query_is_down = till.daraja.list_is_down = True
    bill = done(till.ask(seller, book()))
    till.work()
    till.pass_time(25 * 60, step=30)
    assert till.bill(seller, bill["id"])["state"] == "with_finance"
    assert query("SELECT reason, due_at > created_at FROM finance_case") == [("unresolved", True)]
    asked = till.daraja.asked.count("/mpesa/stkpushquery/v1/query")
    assert 5 < asked <= 30
    till.daraja.query_is_down = till.daraja.list_is_down = False
    till.pass_time(120, step=30)
    assert query(STATUS) == [("READY",)]
    assert query("SELECT count(*) FROM finance_case WHERE closed_at IS NULL") == [(0,)]


def test_a_forged_success_pays_nothing(till, seller, book, query) -> None:
    till.daraja.fates = [Fate(ends="1032")]
    bill = done(till.ask(seller, book()))
    till.work()
    soon(till)
    reference = till.daraja.prompts[0].reference
    assert till.report(callback(reference, "0", "130", "FORGED0001")).status_code == 200
    till.work()
    assert till.bill(seller, bill["id"])["state"] == "checking"
    till.pass_time(180, step=10)
    assert till.bill(seller, bill["id"])["state"] == "not_paid"
    assert query(STATUS) == [("BOOKED",)]


def test_a_real_receipt_of_another_bill_pays_nothing_here(
    till, market, seller, book, query
) -> None:
    done(till.ask(seller, book()))
    till.work()
    till.pass_time(3)
    receipt = till.daraja.prompts[0].receipt
    till.daraja.fates = [Fate(ends="1032")]
    other = done(till.ask(seller, book()))
    till.work()
    soon(till)
    till.report(callback(till.daraja.prompts[1].reference, "0", "130", receipt))
    till.work()
    [(account,)] = query("SELECT reference FROM fee_bill ORDER BY created_at DESC LIMIT 1")
    till.report(confirmation(receipt, account, PRICE), "transfer")
    till.work()
    till.pass_time(30, step=5)
    assert till.bill(seller, other["id"])["state"] != "paid"
    assert query(STATUS) == [("READY",), ("BOOKED",)]


def test_only_m_pesa_with_the_secret_and_from_its_addresses_is_heard(till, seller, book) -> None:
    done(till.ask(seller, book()))
    till.work()
    body = till.daraja.callback()
    assert till.report(body, secret="x" * 40).status_code == 404
    assert till.report(body, secret=REPORT_SECRET[:-1]).status_code == 404
    assert till.report(b"{", "prompt").status_code == 422
    assert till.report(json.dumps({"Body": []}).encode()).status_code == 422
    assert till.report(b"x" * 70_000).status_code == 413
    assert till.report(body, "refund").status_code == 422
    guarded = replace(till.desk, reports_from=(ip_network("196.201.214.0/24"),))
    assert guarded.may_report(ClientAddress("196.201.214.200"))
    assert not guarded.may_report(ClientAddress("203.0.113.9"))
    assert not guarded.may_report(ClientAddress(None))
    till.service.app.state.payment_desk = replace(
        guarded, reports_from=(ip_network("203.0.113.0/28"),)
    )
    assert till.report(body).status_code == 404


def test_a_callback_faster_than_the_reply_is_not_lost(till, seller, book, query) -> None:
    """The payer types quicker than M-Pesa answers our request."""
    asked = done(till.ask(seller, book()))
    real = till.provider.request_prompt

    def slow(request):
        reply = real(request)
        till.service.clock.advance(timedelta(seconds=11))
        assert till.report(till.daraja.callback()).status_code == 200
        return reply

    till.provider.request_prompt = slow
    till.work()
    assert till.bill(seller, asked["id"])["state"] == "paid"
    assert query(EVENTS) == [(1, 0)]


def test_a_stranger_cannot_see_or_pay_and_staff_only_look(
    till, market, seller, book, query
) -> None:
    parcel = book()
    bill = done(till.ask(seller, parcel))
    other = market.seller("Another shop")
    assert other.get(f"/fee-bills/{bill['id']}").status_code == 404
    assert done(other.get("/fee-bills"))["items"] == []
    assert refusal(till.ask(other, parcel)) == (409, "nothing_due")
    prompts = f"/fee-bills/{bill['id']}/prompts"
    assert other.send("POST", prompts, {"phone": PAYER}).status_code == 404
    finance = market.service.join(market.admin, "finance")
    assert done(finance.get(f"/fee-bills/{bill['id']}"))["amount"] == PRICE
    assert finance.send("POST", prompts, {"phone": PAYER}).status_code == 403
    assert market.operations.get("/fee-bills").status_code == 403


@pytest.mark.parametrize(
    "changes",
    [
        {"phone": "12345"},
        {"phone": "+447700900123"},
        {"parcel_ids": []},
        {"expected_total": "0"},
        {"amount": "1.00"},
        {"state": "paid"},
    ],
)
def test_what_cannot_be_a_request_is_refused(till, seller, book, changes) -> None:
    assert till.ask(seller, book(), **changes).status_code == 422


def test_the_amount_is_the_one_on_the_screen(till, seller, book) -> None:
    answer = till.ask(seller, book(), expected_total="1.00")
    assert refusal(answer) == (409, "total_changed")
    assert answer.json()["error"]["details"] == {"total": PRICE, "currency": "KES"}


def test_a_parcel_that_was_cancelled_drops_out(till, seller, book, query) -> None:
    kept, dropped = book(), book()
    till.daraja.fates = [Fate(ends="1032")]
    bill = done(till.ask(seller, kept, dropped))
    till.work()
    soon(till)
    till.report(till.daraja.callback())
    till.work()
    cancel = {"version": 1, "reason": "SOLD_ELSEWHERE"}
    done(seller.send("POST", f"/parcels/{dropped}/cancel", cancel))
    again = seller.send("POST", f"/fee-bills/{bill['id']}/prompts", {"phone": PAYER})
    assert refusal(again) == (409, "bill_closed")
    new = done(till.ask(seller, kept))
    assert till.bill(seller, bill["id"])["state"] == "closed"
    till.work()
    till.pass_time(3)
    assert till.bill(seller, new["id"])["state"] == "paid"


def test_money_for_a_parcel_that_was_cancelled_meanwhile_goes_back(
    till, seller, book, query
) -> None:
    kept, dropped = book(), book()
    done(till.ask(seller, kept, dropped))
    till.work()
    cancel = {"version": 1, "reason": "SOLD_ELSEWHERE"}
    done(seller.send("POST", f"/parcels/{dropped}/cancel", cancel))
    till.pass_time(3)
    assert sorted(query(STATUS)) == [("CANCELLED",), ("READY",)]
    assert query(CASES) == []
    refunds = query("SELECT reason, way, standing, amount::text, parcel_id::text FROM refund_order")
    assert refunds == [("cancelled", "by_hand", "due", PRICE, dropped)]


def test_money_for_a_bill_that_was_given_up(till, seller, book, query) -> None:
    first, second = book(), book()
    till.daraja.fates = [Fate(ends="1032")]
    done(till.ask(seller, first))
    till.work()
    soon(till)
    till.report(till.daraja.callback())
    till.work()
    [(account,)] = query("SELECT reference FROM fee_bill")
    both = done(till.ask(seller, first, second))
    till.work()
    till.pass_time(3)
    assert till.bill(seller, both["id"])["state"] == "paid"
    till.report(till.daraja.pay_by_hand(account, PRICE), "transfer")
    till.work()
    assert query(CASES) == [("paid_for_nothing",)]


def test_nobody_rings_a_phone_all_day(till, seller, book) -> None:
    till.service.app.state.rate_limiter = LocalRateLimiter(till.service.clock)
    parcel, codes = book(), []
    till.daraja.is_down = True
    bill = done(till.ask(seller, parcel))
    for _ in range(6):
        till.work()
        answer = seller.send("POST", f"/fee-bills/{bill['id']}/prompts", {"phone": PAYER})
        codes.append(answer.status_code)
    assert codes[0] == 200
    assert codes[-1] == 429


def test_no_phone_receipt_or_key_reaches_a_log_an_audit_or_the_outbox(
    till, seller, book, query, caplog
) -> None:
    caplog.set_level(logging.DEBUG)
    done(till.ask(seller, book()))
    till.work()
    soon(till)
    till.report(till.daraja.callback())
    till.report(till.daraja.second_word(), "transfer")
    till.work()
    written = [
        caplog.text,
        *(text for [text] in query("SELECT snapshot::text FROM audit_entry")),
        *(text for [text] in query("SELECT payload::text FROM outbox")),
        *(text for [text] in query("SELECT response::text FROM idempotency_record")),
        *(text for [text] in query("SELECT row_to_json(e)::text FROM payment_event e")),
    ]
    receipt = till.daraja.prompts[0].receipt
    for text in [*written[:-2], caplog.text]:
        assert receipt not in text
    for text in written:
        for secret in ("712000999", "254712000", "WANJIKU", REPORT_SECRET, "a-passkey"):
            assert secret not in text


def test_the_database_itself_refuses_a_second_prompt_and_a_second_bill(
    till, seller, book, database: Database
) -> None:
    done(till.ask(seller, book()))
    copy = (
        "INSERT INTO {0} SELECT (json_populate_record(t, json_build_object('id',"
        " gen_random_uuid(){1})::json)).* FROM {0} t"
    )
    with database.cluster.connect_admin(database.name) as connection:
        for table, more, index in (
            ("payment", ", 'idempotency_key', 'another'", "uq_payment_one_prompt"),
            ("fee_bill_line", "", "uq_fee_bill_line"),
        ):
            with pytest.raises(Exception, match=index):
                connection.execute(copy.format(table, more))
            connection.rollback()


def test_no_fee_is_set_that_nobody_could_pay(market) -> None:
    rules = [rule("platform_fee", "10.50")]
    body = {"kind": "platform", "name": "Prices", "currency": "KES", "rules": rules}
    answer = market.operations.send("POST", "/rate-cards", body)
    assert refusal(answer) == (422, "price_not_whole")


@pytest.fixture
def owing(trip):
    trip.market.set("payment.sellers_pay_first", value=True, version=1)
    return trip


def test_unpaid_nobody_can_fetch_it_and_paid_it_goes_all_the_way(owing, query) -> None:
    till = Till(owing.market.service)
    parcel = owing.book()
    owing.road.work()
    assert query("SELECT count(*) FROM access_grant") == [(0,)]
    owing.rider.take(parcel, owing.seller_holder, "COLLECT")
    assert owing.rider.sync()[-1][0] != "APPLIED"
    assert owing.road.status(parcel) == "BOOKED"

    done(till.ask(owing.seller, parcel))
    till.work()
    till.pass_time(3)
    owing.road.work()
    assert owing.road.status(parcel) == "READY"
    assert owing.at_hub(parcel) == parcel
    assert owing.road.status(parcel) == "AT_HUB"


def test_paid_counts_before_the_parcel_has_heard_of_it(till, seller, book, query, market) -> None:
    """Between the confirmation and the message about it, the parcel is still written as booked."""
    parcel = book()
    done(till.ask(seller, parcel))
    till.work()
    soon(till)
    till.report(till.daraja.callback())
    lane = LaneWorker(
        market.service.kernel.transactions, till.consumers, market.service.clock, lane=Lane.PAYMENT
    )
    while lane.deliver_next():
        pass
    assert query(STATUS) == [("BOOKED",)]
    with market.service.kernel.transactions.sessions() as session:
        assert is_fee_paid(session, UUID(parcel))
        assert not is_fee_paid(session, uuid4())


def test_the_bill_keeps_what_the_price_is_made_of_and_claims_nothing_about_it(
    till, seller, book, query
) -> None:
    done(till.ask(seller, book()))
    parts = query("SELECT label, amount::text, taken_as FROM fee_bill_part ORDER BY place")
    assert parts == [
        ("collect", "100.00", "not_said"),
        ("point_handling", "20.00", "not_said"),
        ("platform_fee", "10.00", "ours"),
    ]


def test_a_contract_that_says_so_makes_a_part_the_carriers_money(
    till, market, seller, book, query
) -> None:
    class Contracts:
        def taken_as(self, payee_id, label, at) -> TakenAs:
            return TakenAs.FOR_THE_CARRIER if label == "collect" else TakenAs.OURS

    market.service.app.state.payment_desk = replace(till.desk, carriage_terms=Contracts())
    done(till.ask(seller, book()))
    assert query("SELECT taken_as FROM fee_bill_part ORDER BY place") == [
        ("for_the_carrier",),
        ("ours",),
        ("ours",),
    ]


def test_while_no_seller_is_asked_for_money_a_new_booking_goes_at_once(
    till, market, seller, book, query
) -> None:
    book()
    market.service.clock.advance(timedelta(seconds=1))
    market.set("payment.sellers_pay_first", value=False)
    book()
    assert query("SELECT status, asked::text FROM parcel ORDER BY created_at, id") == [
        ("BOOKED", PRICE),
        ("READY", "0.00"),
    ]
    assert done(seller.get("/fees/due"))["count"] == 1


def test_a_parcel_booked_before_the_price_was_kept_owes_what_it_was_told(
    till, seller, book, query, database: Database
) -> None:
    parcel = book()
    with database.cluster.connect_admin(database.name) as connection:
        connection.execute("UPDATE parcel SET asked = NULL")
    asked = done(till.ask(seller, parcel))
    assert asked["amount"] == "10.00"
    assert query("SELECT label FROM fee_bill_part") == [("platform_fee",)]
    till.work()
    till.pass_time(3)
    assert query(STATUS) == [("READY",)]
