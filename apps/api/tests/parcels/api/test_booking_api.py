from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from itertools import repeat
from uuid import uuid4

import pytest

from app.features.parcels import wiring
from app.features.parcels.domain.values import Destination, TrackingNumber
from app.features.parcels.fakes import HUB, LOCKER, POINT
from app.shared.http.errors import ErrorBody
from easylocker_rules import generate_tracking_number


def refusal(response) -> tuple[int, str]:
    ErrorBody.model_validate(response.json())
    return response.status_code, response.json()["error"]["code"]


def test_booking_stores_the_quoted_price_and_writes_history(seller, rows, query) -> None:
    receipt = seller.book()

    assert receipt["status"] == "BOOKED"
    assert receipt["price"] == {
        "currency": "KES",
        "total": "250.00",
        "lines": [
            {"label": "carriage", "amount": "200.00"},
            {"label": "platform", "amount": "50.00"},
        ],
    }
    counts = [rows(name) for name in ("parcel", "parcel_leg", "parcel_event", "audit_entry")]
    assert counts == [1, 2, 1, 1]
    assert query("SELECT type, actor_kind, from_status, to_status FROM parcel_event") == [
        ("ParcelBooked", "person", None, "BOOKED")
    ]
    assert seller.fakes.capacity.held == {receipt["id"]: POINT}


def test_a_parcel_can_go_to_a_door(seller) -> None:
    address = seller.address()
    receipt = seller.book(seller.offer(Destination("DOOR", address_id=address["id"])))

    shown = seller.get(f"/parcels/{receipt['id']}").json()["destination"]
    assert (shown["kind"], shown["location"]) == ("DOOR", None)
    assert shown["address"]["text"] == "Third floor, Moi Avenue"
    assert seller.fakes.capacity.held == {}


def test_a_repeated_booking_returns_the_first_answer_and_books_once(seller, rows, clock) -> None:
    key, body = uuid4().hex, seller.booking()
    first = seller.send("POST", "/parcels", body, key=key)
    clock.advance(timedelta(minutes=5))
    cancelled = {"version": 1, "reason": "OTHER"}
    seller.send("POST", f"/parcels/{first.json()['id']}/cancel", cancelled)
    again = seller.send("POST", "/parcels", body, key=key)

    assert (first.status_code, again.status_code) == (201, 201)
    assert again.json() == first.json()
    assert again.headers["Idempotency-Replayed"] == "true"
    assert rows("parcel") == 1


def test_the_same_key_with_another_booking_is_refused(seller, rows) -> None:
    key = uuid4().hex
    seller.send("POST", "/parcels", seller.booking(), key=key)
    other = seller.send("POST", "/parcels", seller.booking(), key=key)

    assert other.status_code in {409, 422}
    assert rows("parcel") == 1


def test_parallel_repeats_of_one_booking_book_once(seller, rows) -> None:
    key, body = uuid4().hex, seller.booking()
    with ThreadPoolExecutor(6) as pool:
        answers = list(
            pool.map(lambda _: seller.send("POST", "/parcels", body, key=key), repeat(None, 6))
        )

    assert {answer.status_code for answer in answers} == {201}
    assert all(answer.json() == answers[0].json() for answer in answers)
    assert (rows("parcel"), rows("parcel_event"), rows("audit_entry")) == (1, 1, 1)


def test_one_quote_books_one_parcel_even_in_parallel(seller, rows) -> None:
    body = seller.booking()
    with ThreadPoolExecutor(4) as pool:
        answers = list(pool.map(lambda _: seller.send("POST", "/parcels", body), range(4)))

    assert sorted(answer.status_code for answer in answers) == [201, 409, 409, 409]
    refused = [answer for answer in answers if answer.status_code == 409]
    assert {refusal(answer) for answer in refused} == {(409, "quote_already_booked")}
    assert rows("parcel") == 1


def test_a_recipient_who_must_prepay_cannot_pay_on_delivery(seller, rows) -> None:
    seller.fakes.standings.flagged.add("+254712345678")
    refused = seller.send("POST", "/parcels", seller.booking(pay_on_delivery="500"))

    assert refusal(refused) == (409, "recipient_must_prepay")
    assert (rows("parcel"), seller.fakes.capacity.held) == (0, {})
    seller.book(pay_on_delivery="0")


def test_a_changed_price_is_shown_and_the_new_quote_books(seller, rows) -> None:
    old = seller.offer()
    new = seller.fakes.quotes.reprice(seller.organisation_id, old, 300, seller.clock.now())
    refused = seller.send("POST", "/parcels", seller.booking(old))

    assert refusal(refused) == (409, "price_changed")
    assert refused.json()["error"]["details"] == {
        "quote_id": new.quote_id,
        "option_id": "next-day",
        "before": {"amount": "250.00", "currency": "KES"},
        "after": {"amount": "300.00", "currency": "KES"},
    }
    assert rows("parcel") == 0
    assert seller.book(new)["price"]["total"] == "300.00"


def test_a_refused_booking_can_be_sent_again_with_the_same_key(seller) -> None:
    key, body = uuid4().hex, seller.booking(pay_on_delivery="500")
    seller.fakes.standings.flagged.add("+254712345678")
    assert seller.send("POST", "/parcels", body, key=key).status_code == 409
    seller.fakes.standings.flagged.clear()

    assert seller.send("POST", "/parcels", body, key=key).status_code == 201


def test_an_expired_quote_is_refused(seller, clock) -> None:
    body = seller.booking()
    clock.advance(timedelta(hours=1))

    assert refusal(seller.send("POST", "/parcels", body)) == (409, "quote_expired")


def test_another_sellers_quote_or_address_does_not_exist(seller, rival, rows) -> None:
    quote = seller.send("POST", "/parcels", seller.booking(rival.offer()))
    foreign = Destination("DOOR", address_id=rival.address()["id"])
    address = seller.send("POST", "/parcels", seller.booking(seller.offer(foreign)))

    assert refusal(quote) == (404, "quote_not_found")
    assert refusal(address) == (404, "address_not_found")
    assert rows("parcel") == 0


def test_a_full_place_refuses_and_leaves_nothing_behind(seller, rows) -> None:
    seller.fakes.capacity.room[POINT] = 0
    refused = seller.send("POST", "/parcels", seller.booking())

    assert refusal(refused) == (409, "no_capacity")
    tables = ("parcel", "parcel_leg", "parcel_event", "audit_entry", "outbox")
    assert [rows(name) for name in tables] == [0] * 5


def test_places_that_cannot_take_a_parcel_are_refused(seller) -> None:
    hub = seller.offer(Destination("POINT", location_id=HUB))
    unknown = seller.offer(Destination("POINT", location_id=str(uuid4())))
    body = seller.booking()
    seller.fakes.locations.close(POINT, "DRAINING")
    closed = seller.send("POST", "/parcels", body)

    assert refusal(seller.send("POST", "/parcels", seller.booking(hub)))[1] == "location_not_found"
    missing = seller.send("POST", "/parcels", seller.booking(unknown))
    assert refusal(missing) == (404, "location_not_found")
    assert refusal(closed) == (409, "location_unavailable")
    assert closed.json()["error"]["details"]["status"] == "DRAINING"


def changed(body: dict, path: str, value: object) -> dict:
    *parents, last = path.split(".")
    target = body
    for name in parents:
        target = target[name]
    target[last] = value
    return body


@pytest.mark.parametrize(
    ("path", "value", "code"),
    [
        ("recipient.phone.confirmation", "0712345679", "phone_not_confirmed"),
        ("accepts_prohibited_items_rule", False, "prohibited_items_not_accepted"),
        ("destination", {"kind": "LOCKER", "location_id": LOCKER}, "destination_mismatch"),
    ],
)
def test_wrong_input_has_a_code_of_its_own(seller, rows, path, value, code) -> None:
    response = seller.send("POST", "/parcels", changed(seller.booking(), path, value))

    assert refusal(response) == (422, code)
    assert rows("parcel") == 0


def test_a_parcel_too_big_for_the_option_is_refused(seller) -> None:
    refused = seller.send("POST", "/parcels", changed(seller.booking(), "size.weight_g", 21_000))

    assert refusal(refused) == (409, "parcel_does_not_fit")
    assert refused.json()["error"]["details"]["problems"]


@pytest.mark.parametrize(
    ("path", "value"),
    [
        ("recipient.name", "x" * 121),
        ("recipient.name", "   "),
        ("recipient.name", "A\u0000B"),
        ("recipient.phone.number", "12"),
        ("recipient.phone.number", "0" * 25),
        ("recipient.email", "nobody"),
        ("contents", "x" * 201),
        ("contents", ""),
        ("option_id", "x' OR 1=1"),
        ("size.length_mm", 0),
        ("size.length_mm", 1.5),
        ("size.length_mm", "300"),
        ("size.weight_g", 10**12),
        ("declared_value", "1.005"),
        ("declared_value", "-1"),
        ("declared_value", "1e30"),
        ("pay_on_delivery", "NaN"),
        ("pay_on_delivery", None),
        ("quote_id", "7"),
        ("destination", {"kind": "DOOR", "location_id": POINT}),
        ("destination", {"kind": "POINT", "location_id": POINT, "address_id": POINT}),
    ],
)
def test_input_outside_the_limits_is_refused(seller, rows, path, value) -> None:
    response = seller.send("POST", "/parcels", changed(seller.booking(), path, value))

    assert response.status_code == 422
    assert rows("parcel") == 0


@pytest.mark.parametrize(
    "field",
    [
        "price",
        "price_total",
        "total",
        "platform_fee",
        "currency",
        "status",
        "holder",
        "holder_kind",
        "tracking_number",
        "seller_organisation_id",
        "organisation_id",
        "booked_via",
        "version",
        "id",
    ],
)
def test_mass_assignment_price_refused(seller, rows, field: str) -> None:
    response = seller.send("POST", "/parcels", {**seller.booking(), field: "1"})

    assert response.status_code == 422
    assert response.json()["error"]["fields"][0]["location"] == ["body", field]
    assert rows("parcel") == 0


@pytest.mark.parametrize("path", ["destination", "recipient", "recipient.phone", "size"])
def test_mass_assignment_is_refused_inside_nested_objects(seller, path: str) -> None:
    body = changed(seller.booking(), f"{path}.status", "DELIVERED")

    assert seller.send("POST", "/parcels", body).status_code == 422


class Scripted:
    def __init__(self, digits) -> None:
        self._digits = iter(digits)

    def next(self):
        digit = next(self._digits)
        return TrackingNumber(generate_tracking_number(lambda _: digit))


def test_a_taken_tracking_number_is_replaced(seller, monkeypatch) -> None:
    numbers = Scripted([1, 1, 1, 2])
    monkeypatch.setattr(wiring, "_tracking_numbers", lambda: numbers)

    first, second = seller.book(), seller.book()

    assert first["tracking_number"] != second["tracking_number"]


def test_booking_gives_up_when_no_number_is_free(seller, monkeypatch, rows) -> None:
    numbers = Scripted([1] * 9)
    monkeypatch.setattr(wiring, "_tracking_numbers", lambda: numbers)
    seller.book()

    assert seller.send("POST", "/parcels", seller.booking()).status_code == 503
    assert rows("parcel") == 1


@pytest.mark.parametrize("status", ["pending", "suspended", "closed"])
def test_only_an_active_seller_can_book(seller, query, database, status) -> None:
    key, body = uuid4().hex, seller.booking()
    first = seller.send("POST", "/parcels", body, key=key)
    with database.cluster.connect_admin(database.name) as connection:
        connection.execute("UPDATE organisation SET status = %s", (status,))

    refused = seller.send("POST", "/parcels", seller.booking())
    repeated = seller.send("POST", "/parcels", body, key=key)

    error = refused.json()["error"]
    assert (refused.status_code, error["code"]) == (409, "seller_not_active")
    assert error["details"] == {"status": status}
    assert (repeated.status_code, repeated.json()["id"]) == (201, first.json()["id"])
    assert query("SELECT count(*) FROM parcel") == [(1,)]
