from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

from devdb.identity import done, refusal

NOT_FOUND = (404, "not_found")
KRA_PIN = {"kind": "KRA_PIN", "value": "P051234567X"}
PRIVILEGED = {
    "status",
    "kyc_level",
    "kind",
    "code",
    "limits",
    "role",
    "roles",
    "id",
    "country",
    "legal_type",
    "tax_id_ciphertext",
    "tax_id_blind_index",
    "created_at",
}


def patch(person, organisation_id, **changes):
    body = {"version": 1, **changes}
    return person.send("PATCH", f"/organisations/{organisation_id}", body)


def business(**changes):
    return {"name": "Duka", "legal_type": "business", "phone": "0712 345 678", **changes}


def test_a_new_seller_waits_for_approval_and_its_owner_runs_it(service, seller) -> None:
    organisation = done(seller.get(seller.organisation))
    assert (organisation["kind"], organisation["status"]) == ("seller", "pending")
    assert (organisation["kyc_level"], organisation["version"]) == (0, 1)
    assert organisation["as_of"]
    (held,) = seller.session()["organisations"]
    assert held["roles"] == ["seller_admin"]


def test_staff_register_a_seller_without_joining_it(admin) -> None:
    organisation = done(admin.send("POST", "/organisations", business()))
    assert organisation["phone"] == "+254712345678"
    assert len(admin.session()["organisations"]) == 1
    assert done(admin.get(f"/organisations/{organisation['id']}/members"))["items"] == []


def test_a_repeated_registration_makes_one_organisation(admin, query) -> None:
    key = uuid4().hex
    first = admin.send("POST", "/organisations", business(), key=key)
    repeat = admin.send("POST", "/organisations", business(), key=key)
    assert done(first)["id"] == done(repeat)["id"]
    assert query("SELECT count(*) FROM organisation WHERE kind = 'seller'") == [(1,)]


def test_an_update_changes_only_what_was_sent(seller) -> None:
    before = done(seller.get(seller.organisation))
    after = done(patch(seller, seller.organisation_id, name="New Name", address="Moi Avenue"))
    assert (after["name"], after["address"], after["version"]) == ("New Name", "Moi Avenue", 2)
    assert after["phone"] == before["phone"]
    assert after == {**done(seller.get(seller.organisation)), "as_of": after["as_of"]}


def test_an_old_version_is_refused_with_the_record_as_it_is(admin, seller) -> None:
    done(patch(admin, seller.organisation_id, name="By staff"))
    stale = patch(seller, seller.organisation_id, name="By owner")
    assert refusal(stale) == (409, "stale_version")
    clash = stale.json()["error"]["clash"]
    assert (clash["version"], clash["values"]["name"]) == (2, "By staff")
    assert clash["saved_by"]["role"] == "system_admin"
    assert done(seller.get(seller.organisation))["name"] == "By staff"


def test_fields_the_caller_does_not_own_are_refused(seller) -> None:
    before = done(seller.get(seller.organisation))
    accepted = [
        (field, value)
        for field in PRIVILEGED
        for value in ("active", 3, None)
        if patch(seller, seller.organisation_id, name="Sly", **{field: value}).status_code != 422
    ]
    assert accepted == []
    assert done(seller.get(seller.organisation)) == before


def test_a_registration_takes_no_privileged_field(admin, query) -> None:
    accepted = [
        field
        for field in PRIVILEGED - {"country", "legal_type"} | {"version"}
        if admin.send("POST", "/organisations", business(**{field: "active"})).status_code != 422
    ]
    assert accepted == []
    assert query("SELECT count(*) FROM organisation") == [(1,)]


def test_an_update_needs_a_real_change(seller) -> None:
    for changes in (
        {},
        {"name": None},
        {"phone": None},
        {"name": ""},
        {"version": "1", "name": "x"},
    ):
        assert patch(seller, seller.organisation_id, **changes).status_code == 422, changes


def test_cross_organisation_matrix(seller, rival, query) -> None:
    theirs = rival.organisation
    missing = f"/organisations/{uuid4()}"
    for path in (theirs, missing):
        answers = [
            seller.get(path),
            seller.get(f"{path}/members"),
            seller.send("PATCH", path, {"version": 1, "name": "Taken"}),
            seller.send(
                "POST",
                f"{path}/members",
                {"full_name": "Me", "phone": seller.phone, "role": "seller_admin"},
            ),
        ]
        assert [refusal(answer) for answer in answers] == [NOT_FOUND] * 4
        messages = {answer.json()["error"]["message"] for answer in answers}
        assert messages == {"Organisation not found."}
    assert done(rival.get(theirs))["name"] == "Duka la Pili"
    assert len(done(rival.get(rival.members))["items"]) == 1


def test_a_stale_version_says_nothing_about_another_organisation(seller, rival) -> None:
    for version in (1, 99):
        response = seller.send("PATCH", rival.organisation, {"version": version, "name": "Taken"})
        assert refusal(response) == NOT_FOUND
        assert response.json()["error"]["clash"] is None


def test_a_tax_number_is_sealed_and_shown_masked(admin, query) -> None:
    organisation = done(admin.send("POST", "/organisations", business(tax_id=KRA_PIN)))
    assert organisation["tax_id_masked"] == "••••••••67X"
    ((ciphertext, index),) = query(
        "SELECT tax_id_ciphertext, tax_id_blind_index FROM organisation"
        " WHERE tax_id_ciphertext IS NOT NULL"
    )
    assert b"051234567" not in bytes(ciphertext) + bytes(index)
    for table in ("audit_entry", "idempotency_record", "outbox"):
        assert "051234567" not in str(query(f"SELECT row_to_json(t)::text FROM {table} t"))  # noqa: S608


def test_a_tax_number_belongs_to_one_organisation(seller, rival) -> None:
    spaced = {**KRA_PIN, "value": " p051 234567x "}
    done(patch(seller, seller.organisation_id, tax_id=KRA_PIN))
    refused = patch(rival, rival.organisation_id, tax_id=spaced)
    assert refused.status_code == 409
    assert "tax" not in refused.json()["error"]["message"].lower()
    assert "051234567" not in refused.text


def test_concurrent_registration_unique(admin, query) -> None:
    with ThreadPoolExecutor(4) as pool:
        answers = list(
            pool.map(
                lambda _: admin.send("POST", "/organisations", business(tax_id=KRA_PIN)), range(4)
            )
        )
    assert sorted(answer.status_code for answer in answers) == [201, 409, 409, 409]
    assert query("SELECT count(*) FROM organisation WHERE kind = 'seller'") == [(1,)]


def test_a_tax_number_can_be_removed_and_reused(seller, rival) -> None:
    done(patch(seller, seller.organisation_id, tax_id=KRA_PIN))
    cleared = done(patch(seller, seller.organisation_id, version=2, tax_id=None))
    assert cleared["tax_id_masked"] is None
    done(patch(rival, rival.organisation_id, tax_id=KRA_PIN))


def test_an_invalid_tax_number_is_refused_and_not_repeated(seller) -> None:
    for sent in ({"kind": "KRA_PIN", "value": "051234567"}, {"kind": "CUI", "value": "P05123456X"}):
        response = patch(seller, seller.organisation_id, tax_id=sent)
        assert refusal(response) == (422, "invalid_tax_number")
        assert sent["value"] not in response.text


def test_a_checked_tax_number_stays(seller, database) -> None:
    with database.cluster.connect_admin(database.name) as connection:
        connection.execute("UPDATE organisation SET kyc_level = 1 WHERE kind = 'seller'")
    response = patch(seller, seller.organisation_id, tax_id=KRA_PIN)
    assert refusal(response) == (409, "tax_number_checked")


def test_a_closed_organisation_gives_no_access(seller, admin, database) -> None:
    with database.cluster.connect_admin(database.name) as connection:
        connection.execute("UPDATE organisation SET status = 'closed' WHERE kind = 'seller'")
    assert seller.session()["organisations"] == []
    assert seller.session()["permissions"] == []
    assert seller.get(seller.organisation).status_code == 403
    assert refusal(patch(admin, seller.organisation_id, name="x")) == (409, "organisation_closed")


def test_an_unknown_country_is_refused(admin) -> None:
    response = admin.send("POST", "/organisations", business(country="FR"))
    assert refusal(response) == (422, "unknown_country")
