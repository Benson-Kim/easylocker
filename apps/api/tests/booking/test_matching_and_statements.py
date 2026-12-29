"""Every day M-Pesa's list is held against our records, and every month a seller reads what they
paid and what went back."""

from datetime import timedelta

import pytest
from devdb.daraja import Fate
from devdb.fixtures import Database
from devdb.identity import done, refusal
from devdb.till import Till

PRICE = "130.00"
CANCEL = {"version": 2, "reason": "SOLD_ELSEWHERE"}
KINDS = "SELECT kind, closed_at IS NOT NULL FROM match_difference ORDER BY kind, created_at"


@pytest.fixture
def till(market) -> Till:
    return Till(market.service, can_refund=False)


@pytest.fixture
def seller(market):
    return market.seller()


@pytest.fixture
def shop(market) -> str:
    return market.place()


@pytest.fixture
def people(market):
    """Two of finance. Days pass in these tests, so each asks for a fresh session."""
    joined = [market.service.join(market.admin, "finance") for _ in range(2)]

    def fresh():
        return [market.service.sign_in_again(person) for person in joined]

    return fresh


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
        shown = till.bill(seller, bill["id"])
        assert shown["state"] == "paid"
        return shown

    return new


@pytest.fixture
def execute(database: Database):
    def run(statement: str) -> None:
        with database.cluster.connect_admin(database.name) as connection:
            connection.execute(statement)

    return run


def next_day(till, *, read_the_list: bool = True, days: int = 1) -> int:
    """The list is read through the night, and the job runs until nothing is due."""
    for _ in range(days * 12):
        till.service.clock.advance(timedelta(hours=2))
        if read_the_list:
            till.sweep()
    matched = 0
    while till.match():
        matched += 1
        assert matched < 100
    return matched


def differences(person, query: str = "") -> list[dict]:
    return done(person.get(f"/finance/differences{query}"))["items"]


def give_back_by_hand(till, seller, bill, person, receipt: str = "RETURNED01") -> None:
    done(seller.send("POST", f"/parcels/{bill['parcels'][0]['parcel_id']}/cancel", CANCEL))
    till.work()
    [refund] = done(person.get("/finance/refunds"))["items"]
    path = f"/finance/refunds/{refund['id']}/returned"
    done(person.send("POST", path, {"receipt": receipt}))


def test_a_day_on_which_everything_fits_has_no_difference(till, paid, people, query) -> None:
    till.sweep()
    paid()
    paid(2)
    next_day(till)
    first, _ = people()
    [day] = done(first.get("/finance/matches"))["items"]
    assert (day["lines"], day["lines_total"], day["is_whole"]) == (2, "390.00", True)
    assert (day["payments"], day["payments_total"], day["differences"]) == (2, "390.00", 0)
    assert query(KINDS) == []


def test_a_day_is_matched_once_and_no_day_is_left_out(till, paid, query) -> None:
    till.sweep()
    paid()
    next_day(till, days=4)
    till.match()
    days = [day for (day,) in query("SELECT day FROM daily_match ORDER BY day")]
    assert len(days) == 4
    assert days == [days[0] + timedelta(days=step) for step in range(4)]


def test_a_return_by_hand_is_looked_at_by_somebody_else(till, seller, paid, people, query) -> None:
    till.sweep()
    bill = paid()
    first, _ = people()
    give_back_by_hand(till, seller, bill, first)
    next_day(till)
    recorder, other = people()
    [found] = differences(recorder, "?kind=refund_by_hand")
    assert (found["ours"], found["theirs"], found["receipt"]) == (PRICE, None, "RETURNED01")
    assert found["recorded_by_name"]
    path = f"/finance/differences/{found['id']}/finding"
    assert refusal(recorder.send("POST", path, {"finding": "explained"})) == (403, "same_person")
    done(other.send("POST", path, {"finding": "wrong"}))
    [still] = differences(other)
    assert (still["finding"], still["closed_at"]) == ("wrong", None)
    kinds = done(other.get("/finance/differences/summary"))["kinds"]
    assert kinds[0] == {"kind": "refund_by_hand", "open": 1, "late": 0, "wrong": 1}
    done(other.send("POST", path, {"finding": "explained"}))
    assert differences(other) == []
    again = other.send("POST", path, {"finding": "wrong"})
    assert refusal(again) == (409, "already_settled")


def test_money_that_only_we_have(till, market, seller, shop, people, query) -> None:
    """The query for the prompt says paid, and the list never has it."""
    till.sweep()
    till.daraja.fates = [Fate(is_in_the_list=False)]
    parcel = done(seller.send("POST", "/parcels", market.to_point(seller, shop)))["id"]
    till.ask(seller, parcel)
    till.work()
    till.pass_time(3)
    next_day(till)
    person, _ = people()
    [found] = differences(person)
    assert (found["kind"], found["ours"], found["theirs"]) == ("only_ours", PRICE, None)
    till.daraja.prompts[0].fate.is_in_the_list = True
    next_day(till)
    assert query(KINDS) == [("only_ours", True)]


def test_money_that_only_they_have_closes_when_it_has_an_owner(till, paid, people, query) -> None:
    till.sweep()
    till.daraja.pay_by_hand("MAMA MBOGA", "55.00")
    next_day(till)
    person, _ = people()
    [found] = differences(person)
    assert (found["kind"], found["ours"], found["theirs"]) == ("only_theirs", None, "55.00")
    path = f"/finance/differences/{found['id']}/finding"
    answer = person.send("POST", path, {"finding": "explained"})
    assert refusal(answer) == (409, "needs_an_owner")
    asked = done(person.send("POST", f"/finance/received/{found['received_id']}/give-back", {}))
    path = f"/finance/refunds/{asked['id']}/returned"
    done(person.send("POST", path, {"receipt": "RETURNED02"}))
    assert till.match() == 1
    assert query(KINDS) == [("only_theirs", True)]


def test_another_amount_than_ours(till, paid, people, execute) -> None:
    till.sweep()
    paid()
    till.service.clock.advance(timedelta(minutes=11))
    till.sweep()
    execute("UPDATE received_money SET amount = 120")
    next_day(till)
    person, _ = people()
    [found] = differences(person)
    assert (found["kind"], found["ours"], found["theirs"]) == ("other_amount", PRICE, "120.00")


def test_a_day_without_the_list_waits_and_then_says_so(till, paid, people) -> None:
    till.sweep()
    paid()
    till.daraja.list_is_down = True
    next_day(till)
    person, _ = people()
    assert done(person.get("/finance/matches"))["items"] == []
    next_day(till, days=2)
    person, _ = people()
    [day] = done(person.get("/finance/matches"))["items"]
    assert (day["is_whole"], day["differences"]) == (False, 1)


def test_a_short_outage_is_caught_up_and_the_day_is_whole(till, paid, people) -> None:
    till.sweep()
    paid()
    till.daraja.list_is_down = True
    next_day(till)
    till.daraja.list_is_down = False
    till.service.clock.advance(timedelta(minutes=11))
    till.sweep()
    till.match()
    person, _ = people()
    [day] = done(person.get("/finance/matches"))["items"]
    assert (day["is_whole"], day["differences"]) == (True, 0)


def month_of(till) -> str:
    return f"{till.service.clock.now():%Y-%m}"


def test_a_statement_has_what_was_paid_and_what_went_back(
    till, seller, paid, people, query
) -> None:
    till.sweep()
    bill, month = paid(2), month_of(till)
    first, _ = people()
    give_back_by_hand(till, seller, bill, first)
    statement = done(seller.get(f"/fee-statements/{month}"))
    assert {name: statement[name] for name in ("paid", "not_used", "given_back", "remains")} == {
        "paid": "260.00",
        "not_used": "0.00",
        "given_back": PRICE,
        "remains": PRICE,
    }
    assert sum(float(part["amount"]) for part in statement["parts"]) == 260
    assert statement["is_closed"] is False
    lines = done(seller.get(f"/fee-statements/{month}/lines"))["items"]
    assert [line["kind"] for line in lines] == ["paid", "paid", "given_back"]
    assert lines[2]["tracking_number"] == bill["parcels"][0]["tracking_number"]
    assert sum(float(part["amount"]) for part in lines[0]["parts"]) == 130
    told = f"{statement}{lines}"
    for word in ("payee", "taken_as", "for_the_carrier", "ours", "not_said", "712000999"):
        assert word not in told


def test_the_lines_come_in_pages_without_gaps_or_repeats(till, seller, paid) -> None:
    paid(5)
    month, seen, cursor = month_of(till), [], ""
    while cursor is not None:
        page = done(seller.get(f"/fee-statements/{month}/lines?limit=2{cursor}"))
        seen += [line["id"] for line in page["items"]]
        cursor = f"&cursor={page['next_cursor']}" if page["next_cursor"] else None
    assert (len(seen), len(set(seen))) == (5, 5)


def test_money_that_paid_nothing_is_on_the_statement(till, seller, paid) -> None:
    till.sweep()
    paid()
    till.service.clock.advance(timedelta(minutes=11))
    reference = till.daraja.prompts[0].account
    till.daraja.pay_by_hand(reference, PRICE)
    till.service.clock.advance(timedelta(minutes=1))
    till.sweep()
    statement = done(seller.get(f"/fee-statements/{month_of(till)}"))
    assert (statement["paid"], statement["not_used"]) == (PRICE, PRICE)


def test_a_past_month_stays_as_it_was_and_closes(till, market, seller, paid, people) -> None:
    """What goes back later is in the later month."""
    till.sweep()
    bill, month = paid(), month_of(till)
    while month_of(till) == month:
        next_day(till)
    seller = market.service.sign_in_again(seller)
    before = done(seller.get(f"/fee-statements/{month}"))
    assert (before["is_closed"], before["remains"]) == (True, PRICE)
    first, _ = people()
    give_back_by_hand(till, seller, bill, first)
    after = done(seller.get(f"/fee-statements/{month}"))
    before.pop("as_of"), after.pop("as_of")
    assert after == before
    assert done(seller.get(f"/fee-statements/{month_of(till)}"))["remains"] == f"-{PRICE}"


def test_midnight_is_that_of_nairobi(till, seller, paid, execute) -> None:
    paid()
    execute("UPDATE payment SET confirmed_at = '2026-01-31 21:30:00+00'")
    assert done(seller.get("/fee-statements/2026-01"))["paid"] == "0.00"
    assert done(seller.get("/fee-statements/2026-02"))["paid"] == PRICE


def test_who_reads_a_statement(till, market, seller, paid, people) -> None:
    paid()
    month, other = month_of(till), market.seller("Baba Shoes")
    path = f"/fee-statements/{month}"
    mine = done(seller.get(path))["seller_id"]
    assert done(other.get(path))["paid"] == "0.00"
    assert other.get(f"{path}?seller_id={mine}").status_code == 404
    assert other.get(f"{path}/lines?seller_id={mine}").status_code == 404
    first, _ = people()
    assert refusal(first.get(path)) == (422, "which_seller")
    assert done(first.get(f"{path}?seller_id={mine}"))["paid"] == PRICE
    for wrong in ("2026-13", "26-01", "2026-1"):
        assert seller.get(f"/fee-statements/{wrong}").status_code == 422
    support = market.service.join(market.admin, "rider")
    assert support.get(path).status_code == 403
    for page in ("matches", "differences", "differences/summary"):
        assert seller.get(f"/finance/{page}").status_code == 403
