"""A receipt, one seller's bills, a file for the accountant, and the file of M-Pesa's portal."""

import csv
import io
from datetime import timedelta
from zoneinfo import ZoneInfo

import pytest
from devdb.identity import done, refusal
from devdb.till import Till

PRICE = "130.00"
CANCEL = {"version": 2, "reason": "SOLD_ELSEWHERE"}
HEAD = (
    "Receipt No.,Completion Time,Details,Transaction Status,Paid In,Withdrawn,Balance,Reason Type"
)
KINDS = "SELECT kind, closed_at IS NOT NULL FROM match_difference ORDER BY kind, created_at, id"


@pytest.fixture
def till(market) -> Till:
    return Till(market.service, can_refund=False)


@pytest.fixture
def seller(market):
    return market.seller("=Mama; Mboga")


@pytest.fixture
def shop(market) -> str:
    return market.place()


@pytest.fixture
def finance(market):
    return [market.service.join(market.admin, "finance") for _ in range(2)]


@pytest.fixture
def paid(till, market, seller, shop):
    def new(parcels: int = 1) -> dict:
        booked = [
            done(seller.send("POST", "/parcels", market.to_point(seller, shop)))["id"]
            for _ in range(parcels)
        ]
        bill = done(till.ask(seller, *booked))
        till.work()
        till.pass_time(3)
        return till.bill(seller, bill["id"])

    return new


def month_of(till) -> str:
    return f"{till.service.clock.now():%Y-%m}"


def row(till, receipt: str, came: str, went: str, details: str, reason: str) -> str:
    at = till.service.clock.now().astimezone(ZoneInfo("Africa/Nairobi"))
    return f"{receipt},{at:%d-%m-%Y %H:%M:%S},{details},Completed,{came},{went},,{reason}"


def with_balances(rows: list[str]) -> str:
    balance, shown = 0.0, []
    for one in rows:
        cells = one.split(",")
        balance += float(cells[4] or 0) - abs(float(cells[5] or 0))
        cells[6] = f"{balance:.2f}"
        shown.append(",".join(cells))
    return "\n".join([HEAD, *shown])


def hand_in(person, till, text: str, month: str | None = None):
    body = {"month": month or month_of(till), "text": text}
    return person.send("POST", "/finance/portal-statements", body)


def give_back(till, seller, person, bill, receipt: str) -> dict:
    done(seller.send("POST", f"/parcels/{bill['parcels'][0]['parcel_id']}/cancel", CANCEL))
    till.work()
    [refund] = done(person.get("/finance/refunds"))["items"]
    path = f"/finance/refunds/{refund['id']}/returned"
    done(person.send("POST", path, {"receipt": receipt}))
    return refund


def test_a_receipt_is_found_wherever_it_is(till, seller, paid, finance) -> None:
    till.sweep()
    bill, (person, _) = paid(), finance
    till.service.clock.advance(timedelta(minutes=11))
    till.sweep()
    receipt = till.daraja.prompts[0].receipt
    found = done(person.get(f"/finance/receipts?receipt={receipt.lower()}"))["items"]
    assert [one["where"] for one in found] == ["payment", "received"]
    assert (found[0]["bill_id"], found[0]["amount"]) == (bill["id"], PRICE)
    give_back(till, seller, person, bill, "RETURNED01")
    [gone] = done(person.get("/finance/receipts?receipt=RETURNED01"))["items"]
    assert (gone["where"], gone["seller_id"]) == ("refund", bill["seller_id"])
    assert done(person.get("/finance/receipts?receipt=NOBODY0001"))["items"] == []
    for wrong in ("TLS", "TLS%25", "TLS0000001;x"):
        assert person.get(f"/finance/receipts?receipt={wrong}").status_code == 422
    assert seller.get(f"/finance/receipts?receipt={receipt}").status_code == 403


def test_finance_reads_the_bills_of_one_seller(till, market, seller, paid, finance) -> None:
    bill, (person, _) = paid(), finance
    other = market.seller("Baba Shoes")
    mine = f"?seller_id={bill['seller_id']}"
    assert [one["id"] for one in done(person.get(f"/fee-bills{mine}"))["items"]] == [bill["id"]]
    theirs = f"?seller_id={other.organisation_id}"
    assert done(person.get(f"/fee-bills{theirs}"))["items"] == []
    assert done(person.get(f"/fees/due{theirs}"))["count"] == 0
    assert other.get(f"/fee-bills{mine}").status_code == 404
    assert other.get(f"/fees/due{mine}").status_code == 404
    assert done(seller.get(f"/fee-bills{mine}"))["items"][0]["id"] == bill["id"]


def test_the_file_for_the_accountant(till, seller, paid, finance, query) -> None:
    till.sweep()
    bill, (person, _) = paid(2), finance
    till.daraja.pay_by_hand("0712345678", "55.00")
    till.service.clock.advance(timedelta(minutes=11))
    till.sweep()
    give_back(till, seller, person, bill, "RETURNED01")
    answer = person.get(f"/finance/ledger/{month_of(till)}")
    assert answer.status_code == 200
    assert answer.headers["content-type"] == "text/csv; charset=utf-8"
    assert "attachment" in answer.headers["content-disposition"]
    rows = list(csv.DictReader(io.StringIO(answer.content.decode("utf-8-sig"))))
    kinds = [one["kind"] for one in rows]
    assert (kinds.count("paid"), kinds.count("no_booking"), kinds.count("given_back")) == (6, 1, 1)
    assert sum(float(one["amount"]) for one in rows) == 260 + 55 - 130
    assert rows[0]["seller"] == "'=Mama; Mboga"
    assert {one["parcel"] for one in rows if one["kind"] == "paid"} == {
        part["tracking_number"] for part in bill["parcels"]
    }
    for private in ("712345678", "712000999", "254", "not_said", "ours"):
        assert private not in answer.text.replace(bill["seller_id"], "")
    assert query("SELECT count(*) FROM audit_entry WHERE action = 'ledger.taken'") == [(1,)]
    assert seller.get(f"/finance/ledger/{month_of(till)}").status_code == 403


def test_a_reversal_that_nobody_wrote_down_is_found(till, seller, paid, finance, query) -> None:
    till.sweep()
    bill, (person, other) = paid(), finance
    till.service.clock.advance(timedelta(minutes=11))
    till.sweep()
    receipt = till.daraja.prompts[0].receipt
    text = with_balances(
        [
            row(till, receipt, PRICE, "", "Pay Bill from 2547***999 - WANJIKU", "Pay Bill"),
            row(till, receipt, "", "-5.00", "Charge", "Pay Bill Charge"),
            row(till, "REV0000001", "", "-130.00", f"Reversal of {receipt}", "Reversal"),
        ]
    )
    read = done(hand_in(person, till, text))
    assert (read["lines"], read["is_unbroken"], read["open_differences"]) == (3, True, 1)
    [found] = done(person.get("/finance/differences?kind=gone_without_us"))["items"]
    assert (found["theirs"], found["about_receipt"], found["bill_id"]) == (
        PRICE,
        receipt,
        bill["id"],
    )
    again = done(hand_in(person, till, text))
    assert again["id"] == read["id"]
    kept = query("SELECT string_agg(l::text, ' ') FROM portal_line l")[0][0]
    assert "WANJIKU" not in kept
    assert "2547" not in kept
    done(other.send("POST", f"/finance/differences/{found['id']}/finding", {"finding": "wrong"}))
    assert query(KINDS) == [("gone_without_us", False)]
    assert query("SELECT status FROM payment") == [("paid",)]


def matched_next_day(till) -> None:
    for _ in range(14):
        till.service.clock.advance(timedelta(hours=2))
        till.sweep()
    while till.match():
        pass


def test_a_return_that_the_portal_has_needs_no_second_look(
    till, market, seller, paid, finance, query
) -> None:
    """Unless the file comes from the one who wrote the return down, or has a row missing."""
    till.sweep()
    bill, (recorder, _) = paid(), finance
    receipt = till.daraja.prompts[0].receipt
    came = row(till, receipt, PRICE, "", "x", "Pay Bill")
    give_back(till, seller, recorder, bill, "RETURNED01")
    went = row(till, "RETURNED01", "", "130.00", "Reversal", "Reversal")
    matched_next_day(till)
    assert query(KINDS) == [("refund_by_hand", False)]
    month = f"{till.service.clock.now() - timedelta(days=1):%Y-%m}"
    recorder = market.service.sign_in_again(recorder)
    done(hand_in(recorder, till, with_balances([came, went]), month))
    till.match()
    assert query(KINDS) == [("refund_by_hand", False)]
    [found] = done(recorder.get("/finance/differences"))["items"]
    assert found["in_portal"] is True


def test_a_file_from_somebody_else_closes_it(till, market, seller, paid, finance, query) -> None:
    till.sweep()
    bill, (recorder, other) = paid(), finance
    came = row(till, till.daraja.prompts[0].receipt, PRICE, "", "x", "Pay Bill")
    give_back(till, seller, recorder, bill, "RETURNED01")
    went = row(till, "RETURNED01", "", "130.00", "Reversal", "Reversal")
    matched_next_day(till)
    month = f"{till.service.clock.now() - timedelta(days=1):%Y-%m}"
    other = market.service.sign_in_again(other)
    done(hand_in(other, till, with_balances([came, went]), month))
    till.match()
    assert query(KINDS) == [("refund_by_hand", True)]


def test_a_return_that_the_portal_does_not_have_is_said(
    till, market, seller, paid, finance, query
) -> None:
    till.sweep()
    bill, (recorder, other) = paid(), finance
    till.service.clock.advance(timedelta(days=2))
    early = row(till, "TLS9999991", "10.00", "", "x", "Pay Bill")
    till.service.clock.advance(timedelta(days=2))
    seller = market.service.sign_in_again(seller)
    recorder = market.service.sign_in_again(recorder)
    give_back(till, seller, recorder, bill, "INVENTED01")
    till.service.clock.advance(timedelta(minutes=5))
    late = row(till, "TLS9999992", "10.00", "", "x", "Pay Bill")
    month = month_of(till)
    matched_next_day(till)
    while till.match():
        pass
    other = market.service.sign_in_again(other)
    done(hand_in(other, till, with_balances([early, late]), month))
    [found] = done(other.get("/finance/differences?kind=refund_by_hand"))["items"]
    assert (found["in_portal"], found["closed_at"]) == (False, None)


def test_a_file_never_makes_money(till, seller, finance, query) -> None:
    """Somebody adds a row for a payment that never came."""
    person, _ = finance
    text = with_balances([row(till, "INVENTED01", "5000.00", "", "x", "Pay Bill")])
    done(hand_in(person, till, text))
    assert done(person.get("/finance/received"))["items"] == []
    assert query("SELECT count(*) FROM received_money") == [(0,)]
    [found] = done(person.get("/finance/differences"))["items"]
    assert (found["kind"], found["received_id"]) == ("came_without_us", None)


def test_files_that_are_refused(till, seller, finance, query) -> None:
    person, _ = finance
    good = row(till, "TLS9999991", "10.00", "", "x", "Pay Bill")
    text = with_balances([good])
    assert refusal(hand_in(person, till, text, "2020-01")) == (422, "portal_wrong_month")
    assert refusal(hand_in(person, till, "PK\x03\x04")) == (422, "portal_not_a_table")
    done(hand_in(person, till, text))
    changed = with_balances([good.replace("10.00", "11.00")])
    assert refusal(hand_in(person, till, changed)) == (409, "portal_file_differs")
    assert refusal(hand_in(person, till, f"Short Code: 600999\n{text}"))[1] == (
        "portal_other_short_code"
    )
    assert hand_in(seller, till, text).status_code == 403
    assert query("SELECT count(*) FROM portal_statement") == [(1,)]


def test_only_the_path_for_files_takes_a_long_body(till, finance) -> None:
    person, _ = finance
    lines = [
        row(till, f"TLX{number:07d}", "10.00", "", "x" * 60, "Pay Bill") for number in range(4000)
    ]
    text = with_balances(lines)
    assert len(text) > 400_000
    assert done(hand_in(person, till, text))["lines"] == 4000
    elsewhere = person.send("POST", "/fee-bills", {"parcel_ids": [], "phone": text})
    assert elsewhere.status_code == 413
