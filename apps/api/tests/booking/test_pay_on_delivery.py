"""What a buyer owes a seller on delivery, from the booking to the seller's answer."""

from uuid import uuid4

import pytest
from devdb.identity import done, refusal

from app.features.pay_on_delivery.wiring import RECORD_MISSING
from app.features.payments.domain.terms import PaymentKind, SubjectKind
from app.models import metadata

CANCEL = {"version": 1, "reason": "OTHER"}


def test_without_a_till_nobody_can_book_with_pay_on_delivery(market, query) -> None:
    location, seller = market.place(), market.seller()
    body = market.to_point(seller, location, pay_on_delivery="500")

    assert refusal(seller.send("POST", "/parcels", body)) == (409, "till_needed")

    assert query("SELECT count(*) FROM parcel") == [(0,)]
    receipt = done(seller.send("POST", "/parcels", {**body, "pay_on_delivery": "0"}))
    detail = done(seller.get(f"/parcels/{receipt['id']}"))
    page = done(seller.get("/parcels"))
    for answer in (receipt, detail, page):
        assert answer["pay_on_delivery_available"] is False
    for answer in (receipt, detail, page["items"][0]):
        assert answer["pay_on_delivery_status"] is None
    assert query("SELECT count(*) FROM cod_record") == [(0,)]
    assert refusal(seller.get(f"/pay-on-delivery/{receipt['id']}")) == (404, "not_found")


def test_the_booking_writes_down_what_is_owed_and_to_which_till(counter) -> None:
    seller = counter.seller
    body = counter.market.to_point(seller, counter.shop.holder.id, pay_on_delivery="500")
    receipt = done(seller.send("POST", "/parcels", body))
    done(seller.send("PUT", "/pay-on-delivery/till", {"version": 1, "till": "55509"}))

    payment = counter.payment(receipt["id"])

    assert (payment["amount"], payment["currency"]) == ("500.00", "KES")
    assert (payment["status"], payment["payee_till"]) == ("EXPECTED", "55501")
    assert payment["tracking_number"] == receipt["tracking_number"]
    assert counter.payment(counter.book())["payee_till"] == "55509"
    detail, page = done(seller.get(f"/parcels/{receipt['id']}")), done(seller.get("/parcels"))
    for answer in (receipt, detail, page):
        assert answer["pay_on_delivery_available"] is True
    for answer in (receipt, detail, page["items"][0]):
        assert answer["pay_on_delivery_status"] == "EXPECTED"


def test_a_confirmation_shows_who_gave_it_and_cannot_be_taken_back(counter, query) -> None:
    parcel, clerk = counter.book(), counter.market.service.join(counter.seller, "seller_staff")
    key = uuid4().hex

    first = counter.answer(parcel, "confirm", clerk, key=key, version=1)
    again = counter.answer(parcel, "confirm", clerk, key=key, version=1)

    assert (first.status_code, first.json()["status"]) == (200, "CONFIRMED")
    assert again.json() == first.json()
    assert again.headers["Idempotency-Replayed"] == "true"
    payment, person = counter.payment(parcel), clerk.session()["person"]["id"]
    assert (payment["confirmed_by"], payment["confirmed_by_kind"]) == (person, "seller_session")
    assert payment["confirmed_at"] is not None
    for step in ("confirm", "dispute"):
        assert refusal(counter.answer(parcel, step)) == (409, "not_possible_in_this_state")
    waiver = counter.answer(parcel, "waive", reason="WRONG_AMOUNT")
    assert refusal(waiver) == (409, "not_possible_in_this_state")
    trail = query(
        "SELECT action, actor_id::text FROM audit_entry"
        " WHERE action LIKE 'pay_on_delivery.%' AND subject_kind = 'pay_on_delivery'"
        " ORDER BY subject_version"
    )
    assert [action for action, _ in trail] == [
        "pay_on_delivery.expected",
        "pay_on_delivery.confirmed",
    ]
    assert trail[1][1] == person


def test_a_stale_answer_is_refused_and_shows_what_was_said(counter) -> None:
    parcel = counter.book()
    done(counter.answer(parcel, "confirm"))

    stale = counter.answer(parcel, "waive", version=1, reason="WRONG_AMOUNT")

    assert refusal(stale) == (409, "stale_version")
    assert stale.json()["error"]["clash"]["values"]["status"] == "CONFIRMED"


def test_a_waiver_keeps_its_reason_and_only_a_claim_can_be_disputed(counter, query) -> None:
    parcel = counter.book()
    assert refusal(counter.answer(parcel, "dispute")) == (409, "not_possible_in_this_state")
    assert refusal(counter.answer(parcel, "waive", reason="OTHER")) == (422, "reason_required")
    assert counter.answer(parcel, "waive").status_code == 422

    done(counter.answer(parcel, "waive", reason="OTHER", note="A gift for her birthday"))

    payment = counter.payment(parcel)
    assert (payment["status"], payment["waive_reason"]) == ("WAIVED", "OTHER")
    assert payment["waive_note"] == "A gift for her birthday"
    assert query("SELECT count(*) FROM audit_entry WHERE snapshot::text LIKE '%birthday%'") == [
        (0,)
    ]


def test_another_seller_finds_nothing_and_staff_cannot_answer(counter, query) -> None:
    market, parcel = counter.market, counter.book()
    rival = market.seller("Duka la Pili")
    support = market.service.join(market.admin, "support")

    assert done(rival.get("/pay-on-delivery"))["items"] == []
    assert refusal(rival.get(f"/pay-on-delivery/{parcel}")) == (404, "not_found")
    for step, body in (("confirm", {}), ("dispute", {}), ("waive", {"reason": "WRONG_AMOUNT"})):
        assert refusal(counter.answer(parcel, step, rival, **body)) == (404, "not_found")
        for staff in (support, market.operations, market.admin):
            refused = counter.answer(parcel, step, staff, **body)
            assert refusal(refused) == (403, "missing_permission")
    assert counter.payment(parcel)["version"] == 1

    assert counter.payment(parcel, support)["status"] == "EXPECTED"
    [shown] = done(support.get("/pay-on-delivery"))["items"]
    assert shown["parcel_id"] == parcel
    seen = query(
        "SELECT snapshot->>'view', subject_id::text FROM audit_entry"
        " WHERE action = 'parcels.disclosed' ORDER BY snapshot->>'view'"
    )
    seller_id = counter.seller.organisation_id
    assert seen == [("detail", seller_id), ("list", seller_id)]


@pytest.mark.parametrize(
    ("step", "body"), [("confirm", {}), ("waive", {"reason": "PAID_ANOTHER_WAY"})]
)
def test_the_parcel_goes_only_once_the_seller_answered(counter, step, body) -> None:
    parcel = counter.waiting()
    assert counter.send(counter.releasing(parcel)) == [("CONFLICT", "WRONG_STATE")]
    assert counter.crew.exceptions()[0]["detail"] == "PaymentOutstanding"
    assert counter.crew.world.holder_of(parcel)[0] == "AT_POINT"

    done(counter.answer(parcel, step, **body))

    assert counter.send(counter.releasing(parcel)) == [("APPLIED", None)]
    assert counter.crew.world.holder_of(parcel)[0] == "DELIVERED"


def test_the_list_shows_what_is_not_settled_page_by_page(counter) -> None:
    parcels = []
    for _ in range(4):
        parcels.append(counter.book())
        counter.after(seconds=1)
    settled, cancelled, *open_ones = parcels
    done(counter.answer(settled, "confirm"))
    done(counter.seller.send("POST", f"/parcels/{cancelled}/cancel", CANCEL))

    first = done(counter.seller.get("/pay-on-delivery?limit=1"))
    second = done(counter.seller.get(f"/pay-on-delivery?limit=1&cursor={first['next_cursor']}"))

    assert [page["items"][0]["parcel_id"] for page in (first, second)] == open_ones
    assert second["next_cursor"] is None
    confirmed = done(counter.seller.get("/pay-on-delivery?status=CONFIRMED"))["items"]
    assert [item["parcel_id"] for item in confirmed] == [settled]
    claimed = done(counter.seller.get("/pay-on-delivery?status=CLAIMED_PAID"))["items"]
    assert claimed == []


def test_cod_never_creates_payment(counter, query) -> None:
    done(counter.answer(counter.book(), "confirm"))

    names = [kind.value for kind in (*PaymentKind, *SubjectKind)]
    assert not any("delivery" in name or "cod" in name for name in names)
    for table in ("payment", "payment_event", "fee_bill"):
        assert query(f"SELECT count(*) FROM {table}") == [(0,)]  # noqa: S608
        targets = {key.target_fullname for key in metadata.tables[table].foreign_keys}
        assert not any("cod_record" in target for target in targets)
    columns = {column.name for column in metadata.tables["cod_record"].columns}
    assert not {name for name in columns if "balance" in name or "received" in name}
    assert query("SELECT count(*) FROM outbox WHERE lane = 'payment'") == [(0,)]


def test_a_parcel_the_previous_release_booked_gets_its_record(counter, query) -> None:
    parcel, prepaid = counter.book("700"), counter.book("0")
    transactions, clock = counter.market.service.kernel.transactions, counter.clock
    query("DELETE FROM cod_record RETURNING 1")
    assert refusal(counter.seller.get(f"/pay-on-delivery/{parcel}")) == (404, "not_found")

    assert RECORD_MISSING.run(transactions, clock) == 1
    assert RECORD_MISSING.run(transactions, clock) == 0

    payment = counter.payment(parcel)
    assert (payment["amount"], payment["payee_till"]) == ("700.00", None)
    assert refusal(counter.seller.get(f"/pay-on-delivery/{prepaid}")) == (404, "not_found")
    done(counter.answer(parcel, "confirm"))


@pytest.mark.parametrize("wrong", [{"version": "1"}, {"version": 0}, {}, {"status": "CONFIRMED"}])
def test_an_answer_needs_the_version_it_is_about(counter, wrong) -> None:
    path = f"/pay-on-delivery/{counter.book()}/confirm"
    assert counter.seller.send("POST", path, wrong).status_code == 422
