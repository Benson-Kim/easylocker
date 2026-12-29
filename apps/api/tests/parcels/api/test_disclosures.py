"""Staff who read a seller's personal data leave a record of it."""

from collections import Counter
from dataclasses import replace
from uuid import UUID, uuid4

import pytest
from devdb.clock import FrozenClock
from fastapi.testclient import TestClient

from app.features.parcels.wiring import show_recipient, show_recipients
from app.shared.access import Access, Permission
from app.shared.audit import SqlAuditTrail
from app.shared.pagination import PageRequest
from app.shared.request_context import Actor, RequestContext

ENTRIES = (
    "SELECT action, actor_id::text, actor_role, subject_kind, subject_id::text, snapshot"
    " FROM audit_entry WHERE action LIKE '%.disclosed' ORDER BY subject_id"
)


@pytest.fixture
def support(seller):
    staff = seller.colleague("support")
    staff.organisation_id = str(uuid4())
    return staff


def test_opening_a_parcel_names_who_and_whose(seller, support, query) -> None:
    parcel = seller.book()["id"]

    assert support.get(f"/parcels/{parcel}").status_code == 200

    assert query(ENTRIES) == [
        (
            "parcels.disclosed",
            support.user_id,
            "support",
            "organisation",
            seller.organisation_id,
            {"view": "detail", "records": [parcel]},
        )
    ]


def test_a_list_leaves_one_entry_for_each_seller_and_no_personal_data(
    seller, rival, support, query
) -> None:
    mine, theirs = {seller.book()["id"], seller.book()["id"]}, {rival.book()["id"]}

    for search in ("Achieng", "0712345678", "5678"):
        assert len(support.get(f"/parcels?search={search}").json()["items"]) == 3
    kinds = Counter(entry[5]["search_by"] for entry in query(ENTRIES))
    assert kinds == {"name": 2, "phone": 2, "phone_suffix": 2}

    owners = {entry[4]: set(entry[5]["records"]) for entry in query(ENTRIES)}
    assert owners == {seller.organisation_id: mine, rival.organisation_id: theirs}
    stored = str(query("SELECT * FROM audit_entry"))
    for private in ("Achieng", "712345678", "5678'", "Moi Avenue"):
        assert private not in stored


def test_a_seller_reading_their_own_leaves_nothing(seller, rival, query) -> None:
    parcel, recipient = seller.book()["id"], seller.recipient()["id"]
    for path in ("/parcels", f"/parcels/{parcel}", "/recipients", f"/recipients/{recipient}"):
        assert seller.get(path).status_code == 200
    assert rival.get(f"/parcels/{parcel}").status_code == 404

    assert query(ENTRIES) == []


def test_nothing_is_shown_when_the_record_cannot_be_kept(seller, support, monkeypatch) -> None:
    parcel = seller.book()["id"]
    whole = SqlAuditTrail.record

    def full(self, entry) -> None:
        whole(self, replace(entry, action=None))

    monkeypatch.setattr(SqlAuditTrail, "record", full)
    answer = TestClient(support.client.app, raise_server_exceptions=False).get(
        f"/parcels/{parcel}", headers=support.headers
    )

    assert answer.status_code == 500
    assert "Achieng" not in answer.text


def test_saved_recipients_are_recorded_in_the_same_way(seller, api, clock: FrozenClock, query):
    """No staff role may read them yet. The day one may, this holds."""
    recipient = UUID(seller.recipient()["id"])
    access = Access(everywhere=frozenset({Permission.RECIPIENTS_READ}))
    actor = Actor.person(uuid4(), uuid4(), role="support", access=access)
    with api.state.kernel.transactions.begin(RequestContext(actor, "request-9", clock)) as uow:
        assert show_recipient(uow, recipient).id == recipient
        assert len(show_recipients(uow, "Achieng", PageRequest()).items) == 1

    found = query(ENTRIES)
    assert {(entry[0], entry[4]) for entry in found} == {
        ("saved_recipients.disclosed", seller.organisation_id)
    }
    assert sorted(entry[5]["view"] for entry in found) == ["detail", "list"]
