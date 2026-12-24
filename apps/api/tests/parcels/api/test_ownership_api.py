from uuid import uuid4

import pytest

from app.features.parcels.policy import HELD_BY, ParcelPermission, ParcelPolicy
from app.shared.errors import Forbidden
from app.shared.request_context import Actor


@pytest.fixture
def belongings(seller) -> dict[str, str]:
    address = seller.address()["id"]
    return {
        "parcel": seller.book()["id"],
        "recipient": seller.recipient(address_id=address)["id"],
        "address": address,
    }


BY_ID = [
    ("GET", "/parcels/{parcel}", None),
    ("POST", "/parcels/{parcel}/cancel", {"version": 1, "reason": "OTHER"}),
    ("POST", "/parcels/{parcel}/return", {"version": 1}),
    ("GET", "/recipients/{recipient}", None),
    ("PATCH", "/recipients/{recipient}", {"version": 1, "name": "Taken"}),
]


@pytest.mark.parametrize(("method", "path", "body"), BY_ID)
def test_cross_organisation_matrix(seller, rival, belongings, query, method, path, body) -> None:
    before = query("SELECT version, status FROM parcel"), query("SELECT * FROM saved_recipient")
    unknown = {name: str(uuid4()) for name in belongings}

    foreign = rival.send(method, path.format(**belongings), body)
    missing = rival.send(method, path.format(**unknown), body)

    assert foreign.status_code == missing.status_code == 404
    for name in ("code", "message", "clash", "details"):
        assert foreign.json()["error"][name] == missing.json()["error"][name]
    after = query("SELECT version, status FROM parcel"), query("SELECT * FROM saved_recipient")
    assert after == before


@pytest.mark.parametrize(
    "search", [None, "tracking", "0712345678", "5678", "Achieng", "achi otieno"]
)
def test_lists_and_search_never_show_another_sellers_records(
    seller, rival, belongings, search
) -> None:
    number = seller.get(f"/parcels/{belongings['parcel']}").json()["tracking_number"]
    params = {"search": number if search == "tracking" else search} if search else {}

    assert len(seller.get("/parcels", params=params).json()["items"]) == 1
    assert rival.get("/parcels", params=params).json()["items"] == []
    if search != "tracking":
        assert rival.get("/recipients", params=params).json()["items"] == []


def test_a_cursor_from_another_seller_reveals_nothing(seller, rival) -> None:
    for _ in range(2):
        seller.book()
    cursor = seller.get("/parcels", params={"limit": 1}).json()["next_cursor"]

    assert cursor
    assert rival.get("/parcels", params={"cursor": cursor}).json()["items"] == []


def test_another_sellers_address_cannot_be_attached(seller, rival, belongings) -> None:
    body = {
        "name": "Baraka",
        "phone": {"number": "0722000000", "confirmation": "0722000000"},
        "address_id": belongings["address"],
    }
    mine = rival.recipient()
    edited = {"version": 1, "address_id": belongings["address"]}

    assert rival.send("POST", "/recipients", body).status_code == 404
    assert rival.send("PATCH", f"/recipients/{mine['id']}", edited).status_code == 404


def test_a_replayed_key_of_another_seller_is_not_shared(seller, rival) -> None:
    key = uuid4().hex
    first = seller.send("POST", "/parcels", seller.booking(), key=key)
    other = rival.send("POST", "/parcels", rival.booking(), key=key)

    assert (first.status_code, other.status_code) == (201, 201)
    assert first.json()["id"] != other.json()["id"]


ROUTES = [
    ("GET", "/parcels", None),
    ("POST", "/parcels", "booking"),
    *BY_ID,
    ("GET", "/recipients", None),
    (
        "POST",
        "/recipients",
        {"name": "B", "phone": {"number": "0722000000", "confirmation": "0722000000"}},
    ),
    ("POST", "/addresses", {"text": "Moi Avenue"}),
]


@pytest.mark.parametrize("role", ["rider", "point_staff", "carrier_dispatcher", "operations", ""])
def test_roles_without_the_permission_are_refused_everywhere(seller, belongings, role) -> None:
    outsider = seller.colleague(role)
    if not role:
        del outsider.headers["X-Stub-Role"]
    for method, path, body in ROUTES:
        sent = seller.booking() if body == "booking" else body
        response = outsider.send(method, path.format(**belongings), sent)
        assert response.status_code == 403, f"{method} {path}"


def test_nobody_gets_in_without_signing_in(client, belongings) -> None:
    for method, path, _ in ROUTES:
        response = client.request(
            method, path.format(**belongings), headers={"Idempotency-Key": uuid4().hex}
        )
        assert response.status_code in {401, 422}, f"{method} {path}"


def test_staff_see_the_same_parcels_as_their_administrator(seller, belongings) -> None:
    staff = seller.colleague("seller_staff")

    assert staff.get(f"/parcels/{belongings['parcel']}").status_code == 200


def test_the_policy_names_a_permission_for_each_question() -> None:
    policy = ParcelPolicy()
    questions = [
        policy.read_parcels,
        policy.book,
        policy.cancel,
        policy.request_return,
        policy.read_recipients,
        policy.manage_recipients,
    ]
    assert len(questions) == len(ParcelPermission)
    organisation = uuid4()
    for role in ("seller_admin", "seller_staff"):
        actor = Actor.person(uuid4(), organisation, role=role)
        assert {question(actor).organisation_id for question in questions} == {organisation}
    refused = [
        Actor.anonymous(),
        Actor.device(uuid4(), organisation),
        Actor.person(uuid4(), organisation, role="support"),
    ]
    for actor in refused:
        for question in questions:
            with pytest.raises(Forbidden):
                question(actor)
    assert set(HELD_BY) == {"seller_admin", "seller_staff"}
