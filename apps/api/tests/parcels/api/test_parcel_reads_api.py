from dataclasses import replace
from datetime import timedelta
from typing import get_args
from uuid import uuid4

import pytest
from devdb.written import without_random

from app.features.parcels import queries
from app.features.parcels.domain.events import CustodyChanged, EventHeader
from app.features.parcels.domain.record import UnconfirmedHandoff
from app.features.parcels.domain.values import ConfirmedPhone, RecipientSnapshot
from app.features.parcels.fakes import CARRIER, POINT
from app.features.parcels.ports import RiderCard
from easylocker_rules import Holder
from easylocker_rules.custody import ParcelState


def numbers(seller, **params) -> list[str]:
    response = seller.get("/parcels", params=params)
    assert response.status_code == 200, response.text
    return [item["tracking_number"] for item in response.json()["items"]]


@pytest.fixture
def shelf(seller, real, store, clock):
    """Five parcels, a day apart, oldest first."""
    kept = {}
    people = {
        "BOOKED": ("Achieng Otieno", "+254712345678"),
        "AT_POINT": ("Baraka Mwangi", "+254722000111"),
        "OUT_FOR_DELIVERY": ("Achieng Wanjiru", "+254733999678"),
        "RETURNING": ("O'Brien-Smith Wambui", "+254711111111"),
        "IN_LOCKER": ("Njeri 5678", "+254700000001"),
    }
    for day, (status, (name, phone)) in enumerate(people.items()):
        route = "return" if status == "RETURNING" else "outbound"
        record = replace(
            real(status, seller.organisation_id, route=route),
            booked_at=clock.now() + timedelta(days=day),
            recipient=RecipientSnapshot(name, ConfirmedPhone(phone), None),
        )
        kept[status] = store(record).tracking_number.value
    return kept


@pytest.mark.parametrize(
    ("search", "found"),
    [
        ("0712 345 678", ["BOOKED"]),
        ("+254712345678", ["BOOKED"]),
        ("5678", ["BOOKED"]),
        ("9678", ["OUT_FOR_DELIVERY"]),
        ("achieng", ["OUT_FOR_DELIVERY", "BOOKED"]),
        ("  ACH  oti ", ["BOOKED"]),
        ("o'brien", ["RETURNING"]),
        ("smith wam", ["RETURNING"]),
        ("nobody", []),
        ("!!!", []),
    ],
)
def test_search(seller, shelf, search, found) -> None:
    assert numbers(seller, search=search) == [shelf[status] for status in found]


def test_search_by_tracking_number_as_people_type_it(seller, shelf) -> None:
    wanted = shelf["AT_POINT"]

    assert numbers(seller, search=wanted) == [wanted]
    assert numbers(seller, search=f" {wanted.lower()} ") == [wanted]


HOSTILE = [
    "' OR 1=1 --",
    "'; DROP TABLE parcel; --",
    "%",
    "_",
    "a' | 'b",
    "achieng | baraka",
    "!zawadi",
    "zawadi:*",
    "' || (SELECT recipient_phone FROM parcel LIMIT 1) || '",
    "\\",
    "'''",
    "&&&",
    "()",
    "<->",
    "$1",
    ":search",
    "x" * 120,
    "\u202e\u200b",
    "ß é 漢字",
]


@pytest.mark.parametrize("path", ["/parcels", "/recipients"])
@pytest.mark.parametrize("search", HOSTILE)
def test_search_text_cannot_change_the_query(seller, rival, shelf, rows, path, search) -> None:
    rival.book()
    rival.recipient()
    response = seller.get(path, params={"search": search})

    assert response.status_code == 200
    assert response.json()["items"] == []
    assert rows("parcel") == 6


@pytest.mark.parametrize("search", ["!achieng", "achieng:*", "(achieng)", "'achieng'", "achieng &"])
def test_search_operators_are_read_as_nothing(seller, shelf, search) -> None:
    assert numbers(seller, search=search) == numbers(seller, search="achieng")


@pytest.mark.parametrize("search", ["x" * 121, "a\u0000b", "a\u001bb"])
def test_unusable_search_text_is_refused(seller, search) -> None:
    assert seller.get("/parcels", params={"search": search}).status_code == 422


def test_filters_narrow_and_combine(seller, shelf, clock) -> None:
    def day(count: int) -> str:
        return (clock.now() + timedelta(days=count)).isoformat()

    assert numbers(seller, status="AT_POINT") == [shelf["AT_POINT"]]
    both = numbers(seller, status=["AT_POINT", "BOOKED"])
    assert both == [shelf["AT_POINT"], shelf["BOOKED"]]
    assert numbers(seller, destination_kind="LOCKER") == [shelf["IN_LOCKER"]]
    assert numbers(seller, booked_from=day(3)) == [shelf["IN_LOCKER"], shelf["RETURNING"]]
    assert numbers(seller, booked_before=day(1)) == [shelf["BOOKED"]]
    assert numbers(seller, booked_from=day(1), booked_before=day(2)) == [shelf["AT_POINT"]]
    assert numbers(seller, needs_attention=True) == [shelf["RETURNING"], shelf["BOOKED"]]
    assert numbers(seller, needs_attention=True, search="achieng") == [shelf["BOOKED"]]
    assert numbers(seller, search="achieng", status="DELIVERED") == []


@pytest.mark.parametrize(
    "params",
    [
        {"status": "SHIPPED"},
        {"status": ["BOOKED"] * (len(get_args(ParcelState)) + 1)},
        {"destination_kind": "MOON"},
        {"booked_from": "2030-01-01T00:00:00"},
        {"booked_from": "yesterday"},
        {"limit": 101},
        {"limit": 0},
        {"cursor": "%%%"},
    ],
)
def test_filters_outside_their_values_are_refused(seller, params) -> None:
    assert seller.get("/parcels", params=params).status_code == 422


def test_pages_cover_every_parcel_once(seller, shelf) -> None:
    seen, cursor = [], None
    while True:
        params = {"limit": 2, **({"cursor": cursor} if cursor else {})}
        page = seller.get("/parcels", params=params).json()
        assert len(page["items"]) <= 2
        assert page["as_of"]
        seen += [item["tracking_number"] for item in page["items"]]
        cursor = page["next_cursor"]
        if cursor is None:
            break

    assert seen == list(shelf.values())[::-1]


def test_a_list_item_names_the_destination_and_leaves_the_phone_out(seller) -> None:
    address = seller.address()
    seller.book(pay_on_delivery="500")
    (item,) = seller.get("/parcels").json()["items"]

    assert item["destination"] == {"kind": "POINT", "name": "Mama Njeri Shop"}
    assert item["pay_on_delivery"] == "500.00"
    assert "5678" not in without_random(str(item))
    assert address["text"] == "Third floor, Moi Avenue"


def test_detail_shows_the_price_and_the_destination(seller) -> None:
    parcel = seller.book(pay_on_delivery="500")
    shown = seller.get(f"/parcels/{parcel['id']}").json()

    assert shown["price"] == parcel["price"]
    assert shown["recipient"] == {
        "name": "Achieng Otieno",
        "phone": "+254712345678",
        "email": "achieng@example.org",
        "contact_withheld": False,
    }
    location = shown["destination"]["location"]
    assert (location["id"], location["name"]) == (POINT, "Mama Njeri Shop")
    assert location["opening_hours"][0] == {"weekday": 0, "opens": "08:00", "closes": "18:00"}
    assert shown["as_of"]
    assert shown["can_cancel"] is True
    assert shown["can_request_return"] is False


def leaf_names(value) -> set[str]:
    if isinstance(value, dict):
        return set(value) | {name for item in value.values() for name in leaf_names(item)}
    if isinstance(value, list):
        return {name for item in value for name in leaf_names(item)}
    return set()


def moved(record, version, origin, target, clock, **changes) -> CustodyChanged:
    header = EventHeader(record.id, version, "IN_TRANSIT", "IN_TRANSIT", clock.now(), clock.now())
    event = CustodyChanged(
        header=header,
        movement="COLLECT",
        handover_id=str(uuid4()),
        leg_id=None,
        from_holder=origin,
        to_holder=target,
        names_unknown_leg=False,
        unconfirmed=False,
        manual=False,
    )
    return replace(event, **changes)


@pytest.fixture
def journey(seller, real, store, clock):
    """Seller to a carrier's rider, to the shop, to the seller's own rider. The last one is
    reported by one side only."""
    theirs, ours = Holder("RIDER", str(uuid4())), Holder("RIDER", str(uuid4()))
    shop, start = Holder("LOCATION", POINT), Holder("SELLER", seller.organisation_id)
    parties = seller.fakes.parties
    parties.known_riders = {
        theirs.id: RiderCard("Kamau Njoroge", CARRIER),
        ours.id: RiderCard("Wanjiku Mumo", seller.organisation_id),
    }
    parties.names[seller.organisation_id] = "Soko Shoes"
    record = replace(real("AT_POINT", seller.organisation_id), version=4)
    events = [
        moved(record, 2, start, theirs, clock),
        moved(record, 3, theirs, shop, clock, manual=True),
        moved(record, 4, shop, ours, clock, unconfirmed=True),
    ]
    waiting = UnconfirmedHandoff(events[-1].handover_id, shop, ours, clock.now())
    store(replace(record, unconfirmed=(waiting,)), *events)
    return record, theirs, ours


def test_the_timeline_names_colleagues_and_only_the_organisation_of_others(seller, journey) -> None:
    record, theirs, ours = journey
    shown = seller.get(f"/parcels/{record.id}")
    first, second, third = shown.json()["handoffs"]

    own = {"kind": "SELLER", "organisation": "Soko Shoes", "place": None, "person": None}
    other = {"kind": "RIDER", "organisation": "Boda Express", "place": None, "person": None}
    shop = {
        "kind": "LOCATION",
        "organisation": "Njeri Traders",
        "place": "Mama Njeri Shop",
        "person": None,
    }
    assert (first["from_party"], first["to_party"]) == (own, other)
    assert (second["from_party"], second["to_party"]) == (other, shop)
    assert third["to_party"] == {
        "kind": "RIDER",
        "organisation": "Soko Shoes",
        "place": None,
        "person": "Wanjiku Mumo",
    }
    assert [item["unconfirmed"] for item in (first, second, third)] == [False, False, True]
    assert [item["on_paper"] for item in (first, second, third)] == [False, True, False]
    assert "Kamau" not in shown.text
    assert theirs.id not in shown.text
    assert ours.id not in shown.text


def test_a_seller_never_sees_a_code_or_an_internal_id(seller, journey) -> None:
    names = leaf_names(seller.get(f"/parcels/{journey[0].id}").json())

    forbidden = {"code", "pickup_code", "holder_id", "holder", "handover_id", "device_id"}
    forbidden |= {"grant_id", "rider_id", "payee_organisation_id", "seller_organisation_id"}
    assert names & forbidden == set()
    assert [name for name in names if "code" in name or "grant" in name] == []


def test_a_long_history_shows_the_newest_hand_offs(seller, real, store, clock, monkeypatch) -> None:
    monkeypatch.setattr(queries, "MAX_HANDOFFS", 3)
    shop, rider = Holder("LOCATION", POINT), Holder("RIDER", str(uuid4()))
    record = replace(real("AT_POINT", seller.organisation_id), version=9)
    events = [
        moved(record, version, shop, rider, clock, manual=version == 6) for version in range(2, 7)
    ]
    store(record, *events)
    shown = seller.get(f"/parcels/{record.id}").json()

    assert [item["on_paper"] for item in shown["handoffs"]] == [False, False, True]
    assert shown["has_earlier_handoffs"] is True


def test_the_timeline_never_runs_ahead_of_the_parcel(seller, real, store, clock) -> None:
    shop, rider = Holder("LOCATION", POINT), Holder("RIDER", str(uuid4()))
    record = replace(real("AT_POINT", seller.organisation_id), version=2)
    store(record, *(moved(record, version, shop, rider, clock) for version in (2, 3)))

    assert len(seller.get(f"/parcels/{record.id}").json()["handoffs"]) == 1


def test_a_page_asks_for_its_places_once(seller, monkeypatch) -> None:
    for _ in range(4):
        seller.book()
    asked = []
    known = seller.fakes.locations.cards
    monkeypatch.setattr(
        seller.fakes.locations, "cards", lambda ids: asked.append(set(ids)) or known(ids)
    )

    assert len(numbers(seller)) == 4
    assert asked == [{POINT}]
