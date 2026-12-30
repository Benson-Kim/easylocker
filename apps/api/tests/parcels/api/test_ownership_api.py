from uuid import uuid4

import pytest

from app.features.parcels.policy import ParcelPolicy
from app.shared.access import Access, Permission
from app.shared.errors import Forbidden, MissingPermission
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


@pytest.mark.parametrize("role", ["rider", "point_staff", "finance", "system_admin", ""])
def test_roles_without_the_permission_are_refused_everywhere(seller, belongings, role) -> None:
    outsider = seller.colleague(role)
    for method, path, body in ROUTES:
        sent = seller.booking() if body == "booking" else body
        response = outsider.send(method, path.format(**belongings), sent)
        assert response.status_code == 403, f"{method} {path}"
        assert response.json()["error"]["code"] == "missing_permission"


@pytest.mark.parametrize("role", ["operations", "support"])
def test_the_operators_staff_read_every_sellers_parcels_and_can_only_send_them_back(
    seller, rival, belongings, role
) -> None:
    other = rival.book()["id"]
    staff = seller.colleague(role)
    staff.organisation_id = str(uuid4())

    seen = staff.get("/parcels").json()["items"]
    detail = staff.get(f"/parcels/{other}").json()

    assert {item["id"] for item in seen} == {belongings["parcel"], other}
    assert (detail["can_cancel"], detail["can_request_return"]) == (False, False)
    assert rival.get(f"/parcels/{other}").json()["can_cancel"] is True
    for method, path, body in ROUTES:
        if path.startswith("/parcels") and method == "GET":
            continue
        sent = seller.booking() if body == "booking" else body
        answer = staff.send(method, path.format(**belongings), sent)
        if path.endswith("/return"):
            assert answer.json()["error"]["code"] == "reason_required"
        else:
            assert answer.status_code == 403


def test_a_carriers_dispatcher_may_not_read_parcels_here(seller, belongings) -> None:
    dispatcher = seller.colleague("carrier_dispatcher")
    dispatcher.organisation_id = str(uuid4())

    assert dispatcher.get("/parcels").status_code == 403
    assert dispatcher.get(f"/parcels/{belongings['parcel']}").status_code == 403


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
    policy, organisation = ParcelPolicy(), uuid4()
    questions = {
        Permission.PARCELS_READ: policy.read_parcels,
        Permission.PARCELS_BOOK: policy.book,
        Permission.PARCELS_CANCEL: policy.cancel,
        Permission.PARCELS_RETURN: policy.request_return,
        Permission.RECIPIENTS_READ: policy.read_recipients,
        Permission.RECIPIENTS_MANAGE: policy.manage_recipients,
    }
    for permission, question in questions.items():
        holder = Actor.person(uuid4(), organisation, access=Access(own={permission}))
        others = Actor.person(
            uuid4(), organisation, access=Access(own=set(Permission) - {permission})
        )
        assert question(holder).organisation_id == organisation
        for refused in (others, Actor.anonymous(), Actor.device(uuid4(), organisation)):
            with pytest.raises(MissingPermission):
                question(refused)


def test_a_new_record_needs_one_seller() -> None:
    everywhere = Actor.person(uuid4(), uuid4(), access=Access(everywhere=set(Permission)))
    for question in (ParcelPolicy().book, ParcelPolicy().manage_recipients):
        with pytest.raises(Forbidden, match="Choose the seller"):
            question(everywhere)
