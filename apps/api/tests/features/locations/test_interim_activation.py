from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from typing import Any
from uuid import UUID

import pytest
from devdb.callers import Caller
from devdb.places import EVERY_DAY, HOSTING, Places, terms_of
from sqlalchemy import text

from app.features.identity.domain.roles import OrganisationKind, Role, access_of
from app.shared.access import Permission

INTERIM = "/settings/locations.interim_activation"
WHY = "Contract signed on paper, records to follow"


def prepared(places: Places, **changes: Any) -> str:
    """A location with opening hours and terms, whose records do not exist."""
    location, staff = places.register(places.host(), **changes), places.operations()
    path = f"/locations/{location['id']}"
    hours = {"version": 1, "weekly": EVERY_DAY, "exceptions": []}
    assert staff.send("PUT", f"{path}/opening-hours", hours).status_code == 200
    assert staff.send("PUT", f"{path}/terms", terms_of()).status_code == 200
    return path


def ask(caller: Caller, path: str, version: int = 2) -> Any:
    body = {"version": version, "reason": WHY}
    return caller.send("POST", f"{path}/activation-requests", body)


def decide(caller: Caller, request: Any, step: str = "approve", version: int = 1) -> Any:
    path = f"/activation-requests/{request['id']}/{step}"
    return caller.send("POST", path, {"version": version})


def refusal(answer: Any) -> tuple[int, str]:
    return answer.status_code, answer.json()["error"]["code"]


def switch(places: Places, on: bool, version: int = 0) -> None:
    answer = places.operations().send("PUT", INTERIM, {"version": version, "value": on})
    assert answer.status_code == 200, answer.text


def set_status(places: Places, path: str, status: str) -> None:
    with places.transactions.sessions.begin() as session:
        session.execute(
            text("UPDATE location SET status = :status WHERE id = :id"),
            {"status": status, "id": path.rsplit("/", 1)[1]},
        )


def test_two_people_open_a_location_and_both_steps_are_audited(places: Places, query: Any) -> None:
    path, asker, approver = prepared(places), places.operations(), places.operations()

    asked = ask(asker, path)
    assert asked.status_code == 201, asked.text
    request = asked.json()
    assert (request["status"], request["version"]) == ("open", 1)
    assert request["waived"]
    assert approver.get(path).json()["status"] == "planned"
    waiting = approver.get("/activation-requests?status=open").json()["items"]
    assert [item["id"] for item in waiting] == [request["id"]]

    approved = decide(approver, request)

    assert approved.status_code == 200, approved.text
    assert (approved.json()["status"], approved.json()["version"]) == ("approved", 2)
    assert (approved.json()["requested_by"], approved.json()["decided_by"]) == (
        asker.user_id,
        approver.user_id,
    )
    assert approver.get(path).json()["status"] == "active"
    entries = query(
        "SELECT action, actor_id::text FROM audit_entry WHERE action LIKE 'location.activat%'"
        " ORDER BY created_at, action"
    )
    assert Counter(entries) == {
        ("location.activation_requested", asker.user_id): 1,
        ("location.activation_approved", approver.user_id): 1,
        ("location.activated", approver.user_id): 1,
    }


def test_nobody_approves_their_own_request(places: Places) -> None:
    path, asker = prepared(places), places.operations()
    request = ask(asker, path).json()

    assert refusal(decide(asker, request)) == (403, "second_person_needed")
    assert asker.get(path).json()["status"] == "planned"
    assert decide(asker, request, "decline").status_code == 200


def test_the_database_refuses_one_person_as_both(places: Places) -> None:
    path, asker = prepared(places), places.operations()
    request = ask(asker, path).json()

    with (
        pytest.raises(Exception, match="ck_location_activation_request_two_people"),
        places.transactions.sessions.begin() as session,
    ):
        session.execute(
            text(
                "UPDATE location_activation_request SET status = 'approved',"
                " decided_by = requested_by, decided_at = now() WHERE id = :id"
            ),
            {"id": UUID(request["id"])},
        )


def test_a_stale_approval_returns_409(places: Places) -> None:
    path, staff, approver = prepared(places), places.operations(), places.operations()
    request = ask(staff, path).json()

    assert decide(approver, request, version=2).status_code == 409
    assert staff.send("PATCH", path, {"version": 2, "name": "Another shop"}).status_code == 200
    assert approver.get(f"/activation-requests/{request['id']}").json()["still_applies"] is False
    refused = decide(approver, request)

    assert refused.status_code == 409
    assert refused.json()["error"]["clash"]["values"]["status"] == "open"
    assert staff.get(path).json()["status"] == "planned"


def test_a_request_the_location_outgrew_makes_room_for_a_new_one(places: Places) -> None:
    path, staff, approver = prepared(places), places.operations(), places.operations()
    old = ask(staff, path).json()
    assert refusal(ask(approver, path)) == (409, "activation_already_requested")
    staff.send("PATCH", path, {"version": 2, "name": "Another shop"})

    new = ask(staff, path, version=3).json()

    assert staff.get(f"/activation-requests/{old['id']}").json()["status"] == "lapsed"
    assert refusal(decide(approver, old, version=2)) == (409, "request_closed")
    assert decide(approver, new).status_code == 200


def test_two_approvals_at_once_open_the_location_once(places: Places) -> None:
    path = prepared(places)
    request = ask(places.operations(), path).json()
    together = Barrier(2)

    def approve(caller: Caller) -> int:
        together.wait()
        return int(decide(caller, request).status_code)

    with ThreadPoolExecutor(2) as pool:
        answers = Counter(pool.map(approve, [places.operations(), places.operations()]))

    assert answers == {200: 1, 409: 1}
    assert places.operations().get(path).json()["version"] == 3


def test_a_declined_request_opens_nothing(places: Places) -> None:
    path, approver = prepared(places), places.operations()
    request = ask(places.operations(), path).json()

    assert decide(approver, request, "decline").json()["status"] == "declined"
    assert refusal(decide(approver, request, version=2)) == (409, "request_closed")
    assert approver.get(path).json()["status"] == "planned"


def test_when_the_setting_is_off_nothing_opens_this_way(places: Places) -> None:
    path, staff, approver = prepared(places), places.operations(), places.operations()
    request = ask(staff, path).json()
    switch(places, on=False)

    assert refusal(decide(approver, request)) == (409, "interim_activation_off")
    assert refusal(ask(staff, path)) == (409, "interim_activation_off")
    normal = staff.send("POST", f"{path}/activate", {"version": 2})
    assert refusal(normal) == (409, "location_not_ready")
    assert staff.get(path).json()["status"] == "planned"
    switch(places, on=True, version=1)
    assert decide(approver, request).status_code == 200


def test_hours_and_terms_are_never_waived(places: Places) -> None:
    location = places.register(places.host())

    refused = ask(places.operations(), f"/locations/{location['id']}", version=1)

    assert refusal(refused) == (409, "location_not_ready")
    assert "opening hours" in refused.json()["error"]["message"]


@pytest.mark.parametrize("status", ["suspended", "draining", "fault", "active"])
def test_a_location_that_was_stopped_does_not_reopen_this_way(places: Places, status: str) -> None:
    path, staff, approver = prepared(places), places.operations(), places.operations()
    request = ask(staff, path).json()
    set_status(places, path, status)

    assert refusal(ask(staff, path)) == (409, "location_status")
    assert refusal(decide(approver, request)) == (409, "location_status")
    assert staff.get(path).json()["status"] == status


def test_a_location_that_operations_drained_needs_two_people_again(places: Places) -> None:
    path, staff, approver = prepared(places), places.operations(), places.operations()
    set_status(places, path, "inactive")
    request = ask(staff, path).json()

    assert refusal(decide(staff, request)) == (403, "second_person_needed")
    assert decide(approver, request).status_code == 200


def test_whoever_runs_a_point_can_drain_it_and_not_open_it(places: Places) -> None:
    host = places.host()
    location = places.ready(host)
    path = f"/locations/{location['id']}"
    staff = places.person(
        HOSTING | {Permission.LOCATIONS_OPERATE}, organisation_id=host.organisation_id
    )

    drained = staff.send("POST", f"{path}/drain", {"version": location["version"]}).json()

    assert drained["status"] == "inactive"
    version = drained["version"]
    assert staff.send("POST", f"{path}/activate", {"version": version}).status_code == 403
    assert ask(staff, path, version).status_code == 403
    assert staff.get("/activation-requests").status_code == 403


def test_only_operations_may_open_a_location() -> None:
    holders = {
        role
        for role in Role
        for kind in OrganisationKind
        if Permission.LOCATIONS_ACTIVATE in access_of([role], kind).permissions
    }

    assert holders == {Role.OPERATIONS}
