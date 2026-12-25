"""Two people agree to one step, each signed in as themselves."""

from datetime import timedelta
from uuid import uuid4

import pytest
from devdb.places import places

from app.shared.access import Permission

__all__ = ["places"]

BOTH = {Permission.APPROVALS_DECIDE, Permission.ACCESS_GRANTS_MANAGE}


def refusal(response) -> tuple[int, str]:
    return response.status_code, response.json()["error"]["code"]


@pytest.fixture
def staff(places):
    return lambda: places.person(everywhere=BOTH)


@pytest.fixture
def ask():
    def send(person, subject=None):
        body = {"kind": "extra_code", "subject_id": subject or str(uuid4()), "reason": "Checked"}
        return person.send("POST", "/approvals", body)

    return send


def decide(person, approval, step="approve", version=None):
    body = {"version": version or approval["version"]}
    return person.send("POST", f"/approvals/{approval['id']}/{step}", body)


def test_one_person_asks_and_another_approves(staff, ask) -> None:
    first, second = staff(), staff()
    approval = ask(first).json()
    assert (approval["status"], approval["requested_by"]) == ("open", first.user_id)

    assert refusal(decide(first, approval)) == (403, "second_person_needed")
    agreed = decide(second, approval).json()

    assert (agreed["status"], agreed["decided_by"]) == ("approved", second.user_id)
    assert refusal(decide(staff(), agreed)) == (409, "request_closed")
    assert first.get(f"/approvals/{approval['id']}").json() == agreed


def test_a_declined_request_is_over_and_can_be_asked_again(staff, ask) -> None:
    first, second, subject = staff(), staff(), str(uuid4())
    approval = ask(first, subject).json()
    assert refusal(ask(second, subject)) == (409, "approval_already_requested")

    assert decide(second, approval, "decline").json()["status"] == "declined"

    assert refusal(decide(second, approval, version=2)) == (409, "request_closed")
    assert ask(second, subject).status_code == 201


def test_a_request_nobody_decided_in_time_lapses(places, staff, ask) -> None:
    first, second, subject = staff(), staff(), str(uuid4())
    approval = ask(first, subject).json()
    places.clock.advance(timedelta(hours=72))

    assert refusal(decide(second, approval)) == (409, "approval_expired")
    assert first.get(f"/approvals/{approval['id']}").json()["status"] == "lapsed"
    assert ask(second, subject).status_code == 201


def test_a_stale_approval_returns_409(staff, ask) -> None:
    approval = ask(staff()).json()
    assert refusal(decide(staff(), approval, version=9)) == (409, "stale_version")


def test_only_those_who_may_take_the_step_see_and_approve_it(places, staff, ask) -> None:
    approval = ask(staff()).json()
    other = places.person(everywhere={Permission.APPROVALS_DECIDE})
    own_only = places.person(BOTH)

    assert ask(other).status_code == 403
    assert refusal(decide(other, approval)) == (404, "not_found")
    assert other.get(f"/approvals/{approval['id']}").status_code == 404
    assert other.get("/approvals").json()["items"] == []
    assert ask(own_only).status_code == 403
    assert refusal(decide(own_only, approval)) == (404, "not_found")


def test_requests_are_listed_newest_first_and_by_status(places, staff, ask) -> None:
    person, made = staff(), []
    for _ in range(3):
        made.append(ask(person).json()["id"])
        places.clock.advance(timedelta(minutes=1))
    decide(staff(), person.get(f"/approvals/{made[0]}").json())

    page = person.get("/approvals?limit=2").json()
    rest = person.get(f"/approvals?limit=2&cursor={page['next_cursor']}").json()

    assert [item["id"] for item in (*page["items"], *rest["items"])] == made[::-1]
    assert rest["next_cursor"] is None
    waiting = person.get("/approvals?status=open").json()["items"]
    assert [item["id"] for item in waiting] == made[:0:-1]


def test_the_typed_reason_stays_out_of_the_audit_trail(places, staff, ask, query) -> None:
    decide(staff(), ask(staff()).json())
    entries = query("SELECT action, snapshot::text FROM audit_entry ORDER BY occurred_at, action")
    assert [action for action, _ in entries] == ["approval.approved", "approval.requested"]
    assert all("Checked" not in snapshot for _, snapshot in entries)
