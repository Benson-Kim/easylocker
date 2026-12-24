from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from threading import Barrier
from uuid import UUID, uuid4

import pytest
from devdb.identity import done, refusal

from app.features.identity.commands.documents import AttachDocument
from app.features.identity.domain.document import DocumentKind
from app.features.identity.domain.organisation import Decision
from app.features.identity.fakes import InMemoryDocumentStore
from app.shared.access import Access, Permission
from app.shared.errors import AppError
from app.shared.request_context import Actor, RequestContext

REASON = "The owner answered the phone and sent the permit"
KRA_PIN = {"kind": "KRA_PIN", "value": "P051234567X"}


@pytest.fixture
def operations(service, admin):
    return service.join(admin, "operations")


def decide(staff, seller, step, version=1, reason=REASON):
    body = {"version": version, "reason": reason}
    return staff.send("POST", f"/sellers/{seller.organisation_id}/{step}", body)


def test_a_seller_moves_through_every_decision(operations, seller, query) -> None:
    steps = [("approve", "active"), ("suspend", "suspended"), ("reinstate", "active")]
    for version, (step, status) in enumerate(steps, start=1):
        shown = done(decide(operations, seller, step, version))
        assert (shown["status"], shown["version"]) == (
            status,
            version + 1,
        )

        operations.service.clock.advance(timedelta(seconds=1))

    assert [item["decision"] for item in shown["decisions"]] == [
        "reinstated",
        "suspended",
        "approved",
    ]
    assert {item["reason"] for item in shown["decisions"]} == {REASON}
    audited = query(
        "SELECT action, subject_version, snapshot::text FROM audit_entry"
        " WHERE subject_kind = 'organisation' AND subject_version > 1 ORDER BY subject_version"
    )
    assert [(action, version) for action, version, _ in audited] == [
        ("organisation.approved", 2),
        ("organisation.suspended", 3),
        ("organisation.reinstated", 4),
    ]
    assert not any(REASON in snapshot for _, _, snapshot in audited)


@pytest.mark.parametrize(
    ("before", "refused"),
    [
        ([], ["suspend", "reinstate"]),
        (["approve"], ["approve", "reject", "reinstate"]),
        (["approve", "suspend"], ["approve", "reject", "suspend"]),
        (["reject"], ["approve", "reject", "suspend", "reinstate"]),
    ],
)
def test_a_decision_needs_the_right_state(operations, seller, before, refused) -> None:
    for version, step in enumerate(before, start=1):
        done(decide(operations, seller, step, version))
    for step in refused:
        answer = decide(operations, seller, step, len(before) + 1)
        assert refusal(answer) == (409, "not_possible_in_this_state")


def test_the_queue_shows_who_has_waited_longest_first(service, admin, operations) -> None:
    sellers = [service.seller(admin, f"Shop {number}") for number in range(3)]
    done(decide(operations, sellers[1], "approve"))

    first = done(operations.get("/sellers?limit=1"))
    second = done(operations.get(f"/sellers?limit=1&cursor={first['next_cursor']}"))

    waiting = [first["items"][0]["id"], second["items"][0]["id"]]
    assert sorted(waiting) == sorted([sellers[0].organisation_id, sellers[2].organisation_id])
    assert second["next_cursor"] is None
    [active] = done(operations.get("/sellers?status=active"))["items"]
    assert active["id"] == sellers[1].organisation_id


def test_a_rejected_seller_is_closed_and_may_register_again(operations, seller, rival) -> None:
    done(seller.send("PATCH", seller.organisation, {"version": 1, "tax_id": KRA_PIN}))

    done(decide(operations, seller, "reject", 2))

    held = {item["id"] for item in seller.session()["organisations"]}
    assert seller.organisation_id not in held
    done(rival.send("PATCH", rival.organisation, {"version": 1, "tax_id": KRA_PIN}))


def test_an_approved_tax_number_cannot_be_swapped(operations, seller) -> None:
    done(seller.send("PATCH", seller.organisation, {"version": 1, "tax_id": KRA_PIN}))
    done(decide(operations, seller, "approve", 2))

    for sent in (None, {**KRA_PIN, "value": "P051234568X"}):
        response = seller.send("PATCH", seller.organisation, {"version": 3, "tax_id": sent})
        assert refusal(response) == (409, "tax_number_checked")


def test_a_stale_decision_shows_what_is_there_now(operations, seller) -> None:
    done(decide(operations, seller, "approve"))

    stale = decide(operations, seller, "reject")

    assert stale.status_code == 409
    assert stale.json()["error"]["code"] == "stale_version"


def test_two_colleagues_deciding_at_once_leave_one_decision(
    service, admin, operations, seller, query
) -> None:
    colleague, together = service.join(admin, "operations"), Barrier(2)

    def attempt(sent) -> int:
        together.wait()
        return decide(sent[0], seller, sent[1]).status_code

    with ThreadPoolExecutor(2) as pool:
        answers = Counter(pool.map(attempt, [(operations, "approve"), (colleague, "reject")]))

    assert answers == {200: 1, 409: 1}
    assert query("SELECT count(*) FROM organisation_decision") == [(1,)]


def test_nobody_decides_about_their_own_business(service, admin, operations) -> None:
    owner = service.seller(admin)
    body = {"full_name": "Ops", "phone": operations.phone, "role": "seller_staff"}
    done(owner.send("POST", owner.members, body))

    assert refusal(decide(operations, owner, "approve")) == (409, "own_organisation")


def test_only_sellers_are_decided_about(operations, admin) -> None:
    for unknown in (admin.organisation_id, str(uuid4())):
        body = {"version": 1, "reason": REASON}
        assert refusal(operations.send("POST", f"/sellers/{unknown}/suspend", body)) == (
            404,
            "not_found",
        )
        assert refusal(operations.get(f"/sellers/{unknown}")) == (404, "not_found")


@pytest.mark.parametrize(
    "body",
    [
        {"version": 1},
        {"version": 1, "reason": "  "},
        {"version": 1, "reason": "x" * 501},
        {"version": 1, "reason": REASON, "status": "active"},
        {"version": 1, "reason": REASON, "kyc_level": 9},
    ],
)
def test_a_decision_takes_a_reason_and_nothing_else(operations, seller, body) -> None:
    path = f"/sellers/{seller.organisation_id}/approve"
    assert operations.send("POST", path, body).status_code == 422


def test_a_repeated_decision_is_made_once(operations, seller, query) -> None:
    path, body = f"/sellers/{seller.organisation_id}/approve", {"version": 1, "reason": REASON}
    first, second = (operations.send("POST", path, body, key="k" * 20) for _ in range(2))

    assert done(first)["version"] == done(second)["version"] == 2
    assert query("SELECT count(*) FROM organisation_decision") == [(1,)]


@pytest.fixture
def attach(service, seller):
    store = InMemoryDocumentStore()

    def run(owner=seller, key=None, organisation_id=None) -> str:
        organisation = UUID(organisation_id or owner.organisation_id)
        key = key or f"{organisation}/{uuid4().hex}"
        store.put(key, b"%PDF-1.7 permit", "application/pdf")
        access = Access(own=frozenset({Permission.ORGANISATIONS_UPDATE}))
        actor = Actor.person(uuid4(), UUID(owner.organisation_id), access=access)
        context = RequestContext(actor, uuid4().hex, service.clock)
        with service.kernel.transactions.begin(context) as uow:
            command = AttachDocument(organisation, DocumentKind.PERMIT, key, date(2031, 1, 1))
            return str(service.identity.documents(uow, store).attach(command).id)

    return run


def test_documents_are_shown_and_reviewed_once(operations, seller, attach, query) -> None:
    document = attach()
    path = f"/sellers/{seller.organisation_id}"

    [shown] = done(operations.get(path))["documents"]
    assert (shown["id"], shown["kind"], shown["mime"]) == (document, "permit", "application/pdf")
    assert (shown["size_bytes"], shown["review_status"]) == (15, "pending")
    assert "object_key" not in shown
    review = f"{path}/documents/{document}/accept"
    reviewed = done(operations.send("POST", review, {"version": 1}))

    assert (reviewed["review_status"], reviewed["version"]) == ("accepted", 2)
    stale = operations.send("POST", review, {"version": 1})
    assert (refusal(stale), stale.json()["error"]["clash"]["version"]) == (
        (409, "stale_version"),
        2,
    )
    again = operations.send("POST", f"{path}/documents/{document}/reject", {"version": 2})
    assert refusal(again) == (409, "already_reviewed")
    assert query("SELECT count(*) FROM audit_entry WHERE action = 'document.reviewed'") == [(1,)]


def test_a_document_is_found_only_under_its_own_seller(operations, rival, attach) -> None:
    path = f"/sellers/{rival.organisation_id}/documents/{attach()}/accept"
    assert refusal(operations.send("POST", path, {"version": 1})) == (404, "not_found")


def test_a_document_needs_a_file_of_the_same_organisation(seller, rival, attach) -> None:
    for sent, code in (
        ({"key": f"{rival.organisation_id}/theirs"}, "file_not_found"),
        ({"organisation_id": rival.organisation_id}, "not_found"),
    ):
        with pytest.raises(AppError) as refused:
            attach(**sent)
        assert refused.value.code == code


def test_every_decision_has_a_permission(service) -> None:
    policy, nobody = service.identity.policy, Actor.person(uuid4(), uuid4())
    for decision in Decision:
        with pytest.raises(AppError):
            policy.decide_on_sellers(nobody, decision)
