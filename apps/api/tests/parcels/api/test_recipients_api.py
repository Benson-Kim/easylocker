from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import pytest

OTHER_PHONE = {"number": "0722000000", "confirmation": "+254722000000"}


def test_saving_and_reading_a_recipient(seller) -> None:
    address = seller.address()
    saved = seller.recipient(email="achieng@example.org", address_id=address["id"])

    assert saved["phone"] == "+254712345678"
    assert saved["address"]["text"] == address["text"]
    read = seller.get(f"/recipients/{saved['id']}").json()
    assert {**read, "as_of": None} == {**saved, "as_of": None}


def test_patch_changes_only_what_was_sent(seller) -> None:
    address = seller.address()
    saved = seller.recipient(email="a@example.org", address_id=address["id"])
    path = f"/recipients/{saved['id']}"

    renamed = seller.send("PATCH", path, {"version": 1, "name": "Achieng O."}).json()
    assert (renamed["name"], renamed["phone"]) == ("Achieng O.", saved["phone"])
    assert (renamed["email"], renamed["address"]["id"]) == ("a@example.org", address["id"])
    cleared = seller.send("PATCH", path, {"version": 2, "email": None, "address_id": None}).json()
    assert (cleared["email"], cleared["address"]) == (None, None)
    assert cleared["name"] == "Achieng O."
    moved = seller.send("PATCH", path, {"version": 3, "phone": OTHER_PHONE}).json()
    assert (moved["phone"], moved["version"]) == ("+254722000000", 4)


@pytest.mark.parametrize(
    "body",
    [
        {"version": 1},
        {"name": "No version"},
        {"version": 1, "name": None},
        {"version": 1, "phone": None},
        {"version": 1, "name": "x" * 121},
        {"version": 1, "phone": {"number": "0722000000"}},
        {"version": 1, "phone": {"number": "0722000000", "confirmation": "0722000001"}},
        {"version": 1, "organisation_id": str(uuid4())},
        {"version": 1, "id": str(uuid4())},
        {"version": "1", "name": "Text version"},
    ],
)
def test_patch_refuses_what_it_cannot_apply(seller, body) -> None:
    saved = seller.recipient()

    assert seller.send("PATCH", f"/recipients/{saved['id']}", body).status_code == 422
    assert seller.get(f"/recipients/{saved['id']}").json()["version"] == 1


def test_a_stale_edit_is_answered_with_the_current_values(seller) -> None:
    saved = seller.recipient()
    path = f"/recipients/{saved['id']}"
    seller.colleague("seller_staff").send("PATCH", path, {"version": 1, "name": "First"})
    stale = seller.send("PATCH", path, {"version": 1, "name": "Second"})

    assert stale.status_code == 409
    clash = stale.json()["error"]["clash"]
    assert (clash["version"], clash["values"]["name"]) == (2, "First")
    assert clash["saved_by"]["role"] == "seller_staff"


def test_parallel_edits_have_one_winner(seller) -> None:
    path = f"/recipients/{seller.recipient()['id']}"
    with ThreadPoolExecutor(4) as pool:
        answers = list(
            pool.map(
                lambda n: seller.send("PATCH", path, {"version": 1, "name": f"Name {n}"}),
                range(4),
            )
        )

    assert sorted(answer.status_code for answer in answers) == [200, 409, 409, 409]


def test_a_phone_is_saved_once_for_each_seller(seller, rival, rows) -> None:
    seller.recipient()
    rival.recipient()
    body = {"name": "Again", "phone": {"number": "0712345678", "confirmation": "0712345678"}}
    repeated = seller.send("POST", "/recipients", body)
    second = seller.recipient(phone=OTHER_PHONE)
    clash = seller.send(
        "PATCH", f"/recipients/{second['id']}", {"version": 1, "phone": body["phone"]}
    )

    for response in (repeated, clash):
        assert response.status_code == 409
        assert response.json()["error"]["code"] == "recipient_already_saved"
    assert rows("saved_recipient") == 3


def test_a_repeated_save_and_address_happen_once_and_keep_no_personal_data(
    seller, rows, query
) -> None:
    before = rows("address")
    body = {"name": "Achieng", "phone": {"number": "0712345678", "confirmation": "0712345678"}}
    for path, sent in (("/recipients", body), ("/addresses", {"text": "Moi Avenue"})):
        key = uuid4().hex
        first = seller.send("POST", path, sent, key=key)
        again = seller.send("POST", path, sent, key=key)
        assert (first.status_code, again.status_code) == (201, 201)
        assert again.json() == first.json()
    assert (rows("saved_recipient"), rows("address") - before) == (1, 1)
    kept = str(query("SELECT response FROM idempotency_record"))
    kept += str(query("SELECT snapshot FROM audit_entry"))
    for private in ("Achieng", "712345678", "Moi Avenue"):
        assert private not in kept


def test_recipients_are_paged_and_searched(seller, clock) -> None:
    seller.recipient(name="Achieng Otieno")
    seller.recipient(name="Baraka Mwangi", phone=OTHER_PHONE)

    page = seller.get("/recipients", params={"limit": 1}).json()
    rest = seller.get("/recipients", params={"limit": 1, "cursor": page["next_cursor"]}).json()
    names = [item["name"] for item in page["items"] + rest["items"]]
    assert sorted(names) == ["Achieng Otieno", "Baraka Mwangi"]
    assert rest["next_cursor"] is None
    for search in ("bara", "0722 000 000"):
        (found,) = seller.get("/recipients", params={"search": search}).json()["items"]
        assert found["name"] == "Baraka Mwangi"


@pytest.mark.parametrize(
    "body",
    [
        {"text": ""},
        {"text": "x" * 501},
        {"text": "Moi Avenue", "pin": {"latitude": 91, "longitude": 0}},
        {"text": "Moi Avenue", "pin": {"latitude": 1}},
        {"text": "Moi Avenue", "organisation_id": str(uuid4())},
        {"text": "Moi\u0000Avenue"},
    ],
)
def test_an_unusable_address_is_refused(seller, rows, body) -> None:
    before = rows("address")
    assert seller.send("POST", "/addresses", body).status_code == 422
    assert rows("address") == before


def test_an_address_keeps_its_pin(seller) -> None:
    body = {"text": "Moi Avenue", "pin": {"latitude": -1.2833, "longitude": 36.8167}}
    saved = seller.send("POST", "/addresses", body).json()

    assert (saved["pin_latitude"], saved["pin_longitude"]) == (-1.2833, 36.8167)
