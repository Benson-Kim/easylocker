"""The platform takes goods into its own care only when two people approved it themselves."""

from datetime import timedelta
from uuid import uuid4

import pytest
from devdb.custody import OPERATOR

REFUSED = [("CONFLICT", "WRONG_STATE")]


@pytest.fixture
def unclaimed(crew):
    """An operations device, a shop, and a parcel there whose time to collect is over."""
    office, shop = crew.operations(), crew.place()
    return office, shop, crew.parcel(shop, "EXPIRED")


def take(crew, unclaimed, **named):
    office, shop, parcel = unclaimed
    event = crew.move(
        office, parcel, shop, office, kind="TAKE_CUSTODY", reason="nobody collected it", **named
    )
    return crew.outcomes(crew.send(office, event))


def staff(crew, role="operations"):
    """Someone signed in who is also a member of the operator in the database."""
    person = crew.world.person(member_of=OPERATOR, role=role)
    return crew.world.caller(role, person=person)


def ask(person, parcel):
    body = {"kind": "take_custody", "subject_id": parcel, "reason": "The seller does not answer"}
    return person.send("POST", "/approvals", body)


def approve(person, approval):
    path = f"/approvals/{approval['id']}/approve"
    return person.send("POST", path, {"version": approval["version"]})


def test_two_people_approve_in_their_own_sessions_and_the_device_names_the_approval(
    crew, unclaimed
):
    parcel = unclaimed[2]
    first, second = staff(crew), staff(crew)
    approval = ask(first, parcel).json()
    assert take(crew, unclaimed, approval_id=approval["id"]) == REFUSED
    assert approve(first, approval).status_code == 403
    assert approve(second, approval).status_code == 200

    assert take(crew, unclaimed, approval_id=approval["id"]) == [("APPLIED", None)]

    assert crew.world.holder_of(parcel) == ("IN_CUSTODY", "OPERATOR", str(OPERATOR))
    (kept,) = crew.world.rows("SELECT custody_approval FROM parcel")
    people = kept["custody_approval"]
    assert (people["first_approver_id"], people["second_approver_id"]) == (
        first.user_id,
        second.user_id,
    )
    assert first.get(f"/approvals/{approval['id']}").json()["status"] == "used"


def test_two_names_typed_on_the_device_are_not_an_approval(crew, unclaimed):
    names = [str(crew.world.person(member_of=OPERATOR)) for _ in range(2)]

    assert take(crew, unclaimed, approver_ids=names) == REFUSED

    assert crew.exceptions()[0]["detail"] == "NotApprovedByTwo"
    assert crew.world.holder_of(unclaimed[2])[2] == unclaimed[1].id


def test_a_device_of_the_earlier_release_works_once_those_two_approved(crew, unclaimed):
    one, two, other = (crew.world.person(member_of=OPERATOR) for _ in range(3))
    crew.world.approved(unclaimed[2], (one, two))

    assert take(crew, unclaimed, approver_ids=[str(one), str(other)]) == REFUSED
    assert take(crew, unclaimed, approver_ids=[str(two), str(one)]) == [("APPLIED", None)]


def test_an_approval_is_for_one_parcel_for_once_and_for_a_time(crew, unclaimed):
    _, shop, parcel = unclaimed
    elsewhere = crew.world.approved(crew.parcel(shop, "EXPIRED"))
    assert take(crew, unclaimed, approval_id=elsewhere) == REFUSED
    assert take(crew, unclaimed, approval_id=str(uuid4())) == REFUSED

    late = crew.world.approved(parcel)
    crew.world.clock.advance(timedelta(hours=72))
    assert take(crew, unclaimed, approval_id=late) == REFUSED

    good = crew.world.approved(parcel)
    assert take(crew, unclaimed, approval_id=good) == [("APPLIED", None)]
    (spent,) = crew.world.rows("SELECT status FROM approval WHERE used_at IS NOT NULL")
    assert spent["status"] == "used"


@pytest.mark.parametrize("role", ["rider", "support", "finance", "maintenance"])
def test_employed_riders_and_other_staff_are_not_approvers(crew, unclaimed, role):
    parcel, outsider = unclaimed[2], staff(crew, role)
    assert ask(outsider, parcel).status_code == 403
    approval = ask(staff(crew), parcel).json()
    assert approve(outsider, approval).status_code in (403, 404)


def test_someone_who_lost_the_role_since_no_longer_counts(crew, unclaimed):
    rider = crew.world.person(member_of=OPERATOR, role="rider")
    approval = crew.world.approved(unclaimed[2], (crew.world.person(member_of=OPERATOR), rider))

    assert take(crew, unclaimed, approval_id=approval) == REFUSED
    (kept,) = crew.world.rows("SELECT status FROM approval")
    assert kept["status"] == "approved"


@pytest.mark.parametrize(
    "named",
    [
        lambda a, b: {"approver_ids": [a, a]},
        lambda a, b: {"approver_ids": [a, a, b]},
        lambda a, b: {"approver_ids": [a, b, str(uuid4())]},
        lambda a, b: {"approver_ids": [a]},
        lambda a, b: {"approver_ids": []},
        lambda a, b: {"approval_id": None},
        lambda a, b: {"approval_id": "yes"},
        lambda a, b: {"approval_id": a, "approver_ids": [a, b]},
        lambda a, b: {},
    ],
)
def test_a_malformed_approval_refuses_that_event_and_nothing_behind_it(crew, unclaimed, named):
    office, shop, parcel = unclaimed
    pair = [str(crew.world.person(member_of=OPERATOR)) for _ in range(2)]
    crew.world.approved(parcel, tuple(crew.world.person() for _ in range(2)))
    bad = crew.move(
        office, parcel, shop, office, kind="TAKE_CUSTODY", reason="unclaimed", **named(*pair)
    )

    answer = crew.send(office, bad, crew.beat(office))

    assert crew.outcomes(answer) == [("QUARANTINED", "MALFORMED"), ("APPLIED", None)]
    assert answer["acknowledged_through"] == 2
    assert crew.world.holder_of(parcel)[2] == shop.id
