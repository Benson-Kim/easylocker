from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier
from typing import Any
from uuid import UUID, uuid4

import pytest
from devdb.callers import Caller
from devdb.places import HOSTING, SELLING, SIZE, Places, rule, terms_of
from sqlalchemy import text

from app.features.capacity.wiring import capacity_commands
from app.features.pricing.wiring import parcel_quotes
from app.shared.access import Permission
from app.shared.errors import AppError
from easylocker_rules import ParcelSize

SIZED = "&".join(f"{name}={value}" for name, value in SIZE.items())
DOOR = f"/quotes?from_area=Nairobi+CBD&to_area=nairobi+cbd&{SIZED}"


def draft(owner: Caller, *rules: Any, **changes: Any) -> Any:
    body = {"name": "Prices", "currency": "KES", "rules": list(rules), **changes}
    answer = owner.send("POST", "/rate-cards", body)
    assert answer.status_code == 201, answer.text
    return answer.json()


def send(owner: Caller, card: Any, step: str, **body: Any) -> Any:
    sent = {"version": card["version"], **body}
    return owner.send("POST", f"/rate-cards/{card['id']}/{step}", sent)


def with_fee(places: Places, price: str = "10.00") -> None:
    places.publish(places.operations(), [rule("platform_fee", price)], kind="platform")
    places.publish(places.host(), [rule("return", "80.00")])


def total(places: Places, query: str = DOOR) -> list[str]:
    answer = places.seller().get(query)
    assert answer.status_code == 200, answer.text
    return [option["total"]["amount"] for option in answer.json()["options"]]


def test_a_door_quote_shows_every_payee_and_rule(places: Places) -> None:
    with_fee(places)
    carrier = places.host()
    card = places.publish(carrier, [rule("door", "150.50")])

    quote = places.seller().get(DOOR).json()

    [option] = quote["options"]
    assert (option["service"], option["total"]["amount"]) == ("next_day", "160.50")
    door, fee = option["lines"]
    assert door["payee_organisation_id"] == carrier.organisation_id
    assert (door["rule_id"], door["rule_version"]) == (card["rules"][0]["id"], 1)
    assert fee["kind"] == "platform_fee"
    assert {item["service"] for item in quote["missing"]} == {"same_day", "standard"}
    assert quote["as_of"]


def test_the_same_question_gets_the_same_answer(places: Places) -> None:
    with_fee(places)
    for _ in range(3):
        places.publish(places.host(), [rule("door", "150.00")])

    answers = [places.seller().get(DOOR).json() for _ in range(3)]

    assert answers[0]["options"]
    assert answers[0]["options"] == answers[1]["options"] == answers[2]["options"]
    assert len({answer["quote_id"] for answer in answers}) == 3


def test_a_point_quote_uses_its_terms_and_a_full_point_never_appears(places: Places) -> None:
    with_fee(places)
    places.publish(places.host(), [rule("collect", "100.00")])
    location = places.ready(max_parcels=1, commission="25.00")["id"]
    query = f"/quotes?from_area=Nairobi+CBD&location_id={location}&{SIZED}"
    assert total(places, query) == ["135.00"]

    parcel = places.parcel()
    places.run(
        lambda uow: capacity_commands(uow).reserve(parcel, UUID(location), ParcelSize(**SIZE))
    )

    quote = places.seller().get(query).json()
    assert quote["options"] == []
    assert [item["reason"] for item in quote["missing"]] == ["location_unavailable"]


def test_a_new_card_takes_over_at_its_date(places: Places) -> None:
    with_fee(places)
    carrier = places.host()
    old = places.publish(carrier, [rule("door", "100.00")])
    new = draft(carrier, rule("door", "200.00"))
    start = places.clock.now() + timedelta(days=1)

    published = send(carrier, new, "publish", effective_from=start.isoformat())

    assert published.status_code == 200
    ended = carrier.get(f"/rate-cards/{old['id']}").json()
    assert (ended["effective_to"], ended["version"]) == (published.json()["effective_from"], 3)
    places.clock.advance(timedelta(days=1) - timedelta(microseconds=1))
    assert total(places) == ["110.00"]
    places.clock.advance(timedelta(microseconds=1))
    assert total(places) == ["210.00"]


def test_cards_cannot_be_published_out_of_order(places: Places) -> None:
    carrier = places.host()
    planned, sooner = draft(carrier, rule("door", "1.00")), draft(carrier, rule("door", "2.00"))
    later = (places.clock.now() + timedelta(days=9)).isoformat()
    assert send(carrier, planned, "publish", effective_from=later).status_code == 200

    refused = send(carrier, sooner, "publish")

    assert (refused.status_code, refused.json()["error"]["code"]) == (
        409,
        "later_rate_card_planned",
    )
    past = (places.clock.now() - timedelta(seconds=1)).isoformat()
    assert send(carrier, sooner, "publish", effective_from=past).status_code == 422


def test_two_cards_published_at_once_leave_one_in_force(places: Places) -> None:
    carrier = places.host()
    cards = [draft(carrier, rule("door", f"{price}.00")) for price in (1, 2)]
    together = Barrier(2)

    def publish(card: Any) -> int:
        together.wait()
        return int(send(carrier, card, "publish").status_code)

    with ThreadPoolExecutor(2) as pool:
        results = Counter(pool.map(publish, cards))

    assert results == {200: 1, 409: 1}
    published = carrier.get("/rate-cards?status=published").json()["items"]
    assert len([card for card in published if card["effective_to"] is None]) == 1


def test_a_retired_card_no_longer_prices(places: Places) -> None:
    with_fee(places)
    carrier = places.host()
    card = places.publish(carrier, [rule("door", "100.00")])

    assert send(carrier, card, "retire").json()["status"] == "retired"

    assert total(places) == []
    assert send(carrier, {**card, "version": 3}, "retire").status_code == 409


def test_published_rules_never_change(places: Places) -> None:
    carrier = places.host()
    card = draft(carrier, rule("door", "100.00"))
    path = f"/rate-cards/{card['id']}"
    body = {"version": 1, "name": "Better", "rules": [rule("door", "90.00")]}

    rewritten = carrier.send("PUT", path, body).json()
    stale = carrier.send("PUT", path, body)
    published = send(carrier, rewritten, "publish").json()
    refused = carrier.send("PUT", path, {**body, "version": published["version"]})

    assert (rewritten["rules_version"], rewritten["name"]) == (2, "Better")
    assert rewritten["rules"][0]["id"] != card["rules"][0]["id"]
    assert (stale.status_code, stale.json()["error"]["clash"]["version"]) == (409, 2)
    assert (refused.status_code, refused.json()["error"]["code"]) == (409, "rate_card_published")
    assert published["rules"] == rewritten["rules"]


@pytest.mark.parametrize(
    "extra",
    [
        {"status": "published"},
        {"version": 9},
        {"effective_from": "2030-01-01T00:00:00Z"},
        {"payee_organisation_id": str(uuid4())},
    ],
)
def test_mass_assignment_is_refused(places: Places, extra: dict[str, Any]) -> None:
    carrier = places.host()
    body = {"name": "Prices", "currency": "KES", "rules": []}

    assert carrier.send("POST", "/rate-cards", {**body, **extra}).status_code == 422
    bad_rule = {**rule("door", "1.00"), "payee_organisation_id": str(uuid4())}
    assert carrier.send("POST", "/rate-cards", {**body, "rules": [bad_rule]}).status_code == 422


@pytest.mark.parametrize("price", ["-1", "1.005", "NaN", "Infinity", "99999999999.00"])
def test_a_price_is_exact_money(places: Places, price: str) -> None:
    body = {"name": "Prices", "currency": "KES", "rules": [rule("door", price)]}

    assert places.host().send("POST", "/rate-cards", body).status_code == 422


def test_cross_organisation_matrix(places: Places) -> None:
    owner, stranger = places.host(), places.host()
    card = draft(owner, rule("door", "100.00"))
    path = f"/rate-cards/{card['id']}"
    body = {"version": 1, "name": "Mine", "rules": []}

    assert stranger.get(path).status_code == 404
    assert stranger.send("PUT", path, body).status_code == 404
    assert send(stranger, card, "publish").status_code == 404
    assert send(stranger, card, "retire").status_code == 404
    assert stranger.get("/rate-cards").json()["items"] == []
    new = {"name": "Prices", "currency": "KES", "rules": []}
    named = {**new, "organisation_id": owner.organisation_id}
    assert stranger.send("POST", "/rate-cards", named).status_code == 403
    assert places.operations().send("POST", "/rate-cards", named).status_code == 201
    unknown = {**new, "organisation_id": str(uuid4())}
    assert places.operations().send("POST", "/rate-cards", unknown).status_code == 404


def test_only_the_platform_sets_its_fee(places: Places) -> None:
    fee = {"name": "Fee", "currency": "KES", "rules": [rule("platform_fee", "0.00")]}
    platform = {**fee, "kind": "platform"}
    pretender = places.person(HOSTING | {Permission.PLATFORM_RATES_MANAGE})
    clerk = places.person(everywhere=HOSTING)

    assert places.host().send("POST", "/rate-cards", fee).status_code == 422
    for caller in (places.host(), pretender, clerk):
        assert caller.send("POST", "/rate-cards", platform).status_code == 403
    card = draft(places.operations(), rule("platform_fee", "10.00"), kind="platform")
    assert send(clerk, card, "publish").status_code == 403


def test_sellers_read_published_cards_and_no_others(places: Places) -> None:
    carrier = places.host()
    published = places.publish(carrier, [rule("door", "100.00")])
    hidden = draft(carrier, rule("door", "50.00"))
    seller = places.seller()

    listed = seller.get("/rate-cards/published").json()["items"]

    assert [card["id"] for card in listed] == [published["id"]]
    assert "version" not in listed[0]
    detail = seller.get(f"/rate-cards/published/{published['id']}").json()
    assert detail["rules"][0]["terms"]["price"]["amount"] == "100.00"
    assert seller.get(f"/rate-cards/published/{hidden['id']}").status_code == 404
    assert seller.get(f"/rate-cards/{published['id']}").status_code == 403
    assert send(seller, published, "retire").status_code == 403


def test_a_card_in_another_currency_is_not_published(places: Places) -> None:
    carrier = places.host()

    refused = send(carrier, draft(carrier, rule("door", "1.00"), currency="USD"), "publish")

    assert (refused.status_code, refused.json()["error"]["code"]) == (409, "currency_not_used")


@pytest.mark.parametrize(
    "query",
    [
        f"/quotes?from_area=Nairobi+CBD&{SIZED}",
        "/quotes?from_area=Nairobi+CBD&to_area=Nairobi+CBD",
        f"/quotes?from_area=%20&to_area=Nairobi+CBD&{SIZED}",
    ],
)
def test_incomplete_quote_requests_are_refused(places: Places, query: str) -> None:
    assert places.seller().get(query).status_code == 422


def test_a_quote_needs_the_right_to_book(places: Places) -> None:
    assert places.person(HOSTING).get(DOOR).status_code == 403
    assert places.person(SELLING).get(DOOR).status_code == 200


def chosen(places: Places, option_id: str) -> tuple[bool, str] | str:
    """Whether the option still stands, and what it costs now."""
    try:
        found = places.run(
            lambda uow: parcel_quotes(uow.session, uow.context.now()).chosen(option_id)
        )
    except AppError as error:
        return error.code
    return found.stands, str(found.option.total.amount)


def test_a_booking_prices_again_and_refuses_what_changed(places: Places) -> None:
    with_fee(places)
    carrier = places.host()
    places.publish(carrier, [rule("door", "100.00")])
    option = places.seller().get(DOOR).json()["options"][0]["id"]

    assert chosen(places, option) == (True, "110.00")
    places.clock.advance(timedelta(minutes=29))
    assert chosen(places, option) == (True, "110.00")
    dearer = places.publish(carrier, [rule("door", "120.00")])
    assert chosen(places, option) == (False, "130.00")
    send(carrier, dearer, "retire")
    assert chosen(places, option) == "quote_changed"
    places.clock.advance(timedelta(minutes=1))
    assert chosen(places, option) == "quote_expired"


def test_the_new_price_has_an_id_that_stands(places: Places) -> None:
    with_fee(places)
    carrier = places.host()
    places.publish(carrier, [rule("door", "100.00")])
    option = places.seller().get(DOOR).json()["options"][0]["id"]
    places.clock.advance(timedelta(minutes=1))
    places.publish(carrier, [rule("door", "120.00")])

    def again(option_id: str) -> Any:
        return places.run(
            lambda uow: parcel_quotes(uow.session, uow.context.now()).chosen(option_id)
        )

    new = again(option)

    assert (new.stands, str(new.quoted_total.amount)) == (False, "110.00")
    assert again(new.option.id).stands


def test_a_booking_notices_changed_point_terms(places: Places) -> None:
    with_fee(places)
    places.publish(places.host(), [rule("collect", "100.00")])
    location = places.ready()["id"]
    query = f"/quotes?from_area=Nairobi+CBD&location_id={location}&{SIZED}"
    option = places.seller().get(query).json()["options"][0]["id"]
    assert chosen(places, option) == (True, "130.00")

    staff = places.operations()
    staff.send("PUT", f"/locations/{location}/terms", terms_of(1, commission="21.00"))

    assert chosen(places, option) == (False, "131.00")


@pytest.mark.parametrize(
    "areas", ["from_area=Atlantis&to_area=Westlands", "from_area=Westlands&to_area=Atlantis"]
)
def test_an_area_that_is_not_listed_is_refused(places: Places, areas: str) -> None:
    refused = places.seller().get(f"/quotes?{areas}&{SIZED}")

    assert (refused.status_code, refused.json()["error"]["code"]) == (422, "unknown_area")


@pytest.mark.parametrize("status", ["suspended", "closed"])
def test_a_stopped_organisation_s_cards_price_nothing(places: Places, status: str) -> None:
    with_fee(places)
    carrier = places.host()
    places.publish(carrier, [rule("door", "100.00")])
    option = places.seller().get(DOOR).json()["options"][0]["id"]

    def become(status: str) -> None:
        with places.transactions.sessions.begin() as session:
            session.execute(
                text("UPDATE organisation SET status = :status WHERE id = :id"),
                {"status": status, "id": carrier.organisation_id},
            )

    become(status)
    assert total(places) == []
    assert chosen(places, option) == "quote_changed"
    become("active")
    assert total(places) == ["110.00"]
