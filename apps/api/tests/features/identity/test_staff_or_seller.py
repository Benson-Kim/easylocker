"""One person is either platform staff or a member of a seller, never both."""

from concurrent.futures import ThreadPoolExecutor
from contextlib import suppress
from threading import Barrier, BrokenBarrierError

import pytest
from devdb.identity import done, refusal

from app.features.identity.adapters.repositories import SqlMemberships

STAYS_OUT = (403, "staff_stay_outside")
MUST_LEAVE = (409, "leave_other_organisations_first")
BUSINESS = {"name": "Side", "legal_type": "business", "phone": "0712345670"}


def role_of(admin, phone):
    return next(item for item in done(admin.get(admin.members))["items"] if item["phone"] == phone)


def invite(inviter, phone, role):
    body = {"full_name": "Asha", "phone": phone, "role": role}
    return inviter.send("POST", inviter.members, body)


class Someone:
    """A person with a password, and the ways that are open to become staff or a seller. All that
    is left is one step: their own answer, or that of the second person who agrees."""

    def __init__(self, service, admin, seller, staff_by: str, seller_by: str) -> None:
        self.service, self.admin, self.seller = service, admin, seller
        self.phone = service.new_number()
        self._staff_by, self.seller_by = staff_by, seller_by
        accepting = staff_by == "accepting"
        self._asked = (
            service.give_staff(admin, self.phone, "support", "Asha")
            if accepting
            else done(invite(admin, self.phone, "rider"))
        )
        service.set_password(self.phone)
        self.person = service.sign_in(self.phone)
        if not accepting:
            done(self.person.send("POST", f"/invitations/{self._asked['id']}/accept"))
        if staff_by == "joining again":
            done(self._remove(service.give_staff(admin, self.phone, "support")))
        self.offer = done(invite(seller, self.phone, "seller_staff"))
        if not accepting:
            self._request = self._ask()

    def _ask(self):
        if self.service.approver is None:
            self.service.join(self.admin, "operations")
        about = {"full_name": "Asha", "phone": self.phone}
        if self._staff_by == "a new role":
            held = role_of(self.admin, self.phone)
            about = {"member": {"id": held["id"], "version": held["version"]}}
        body = {"organisation_id": self.admin.organisation_id, "role": "support", **about}
        asked = self.admin.send("POST", "/staff-requests", {**body, "reason": "We need help"})
        return done(asked)

    def _remove(self, held):
        path = f"{self.admin.members}/{held['id']}/remove"
        return self.admin.send("POST", path, {"version": held["version"]})

    def become_staff(self):
        if self._staff_by == "accepting":
            return self.person.send("POST", f"/invitations/{self._asked['id']}/accept")
        path = f"/staff-requests/{self._request['id']}/approve"
        return self.service.approver.send("POST", path, {"version": 1})

    def become_seller(self):
        if self.seller_by == "accepting":
            return self.person.send("POST", f"/invitations/{self.offer['id']}/accept")
        return self.person.send("POST", "/organisations", BUSINESS)


@pytest.fixture(params=["accepting", "a new role", "a second role", "joining again"])
def staff_by(request) -> str:
    return request.param


@pytest.fixture(params=["accepting", "registering"])
def seller_by(request) -> str:
    return request.param


@pytest.fixture
def someone(service, admin, seller, staff_by, seller_by) -> Someone:
    return Someone(service, admin, seller, staff_by, seller_by)


BOTH = """
SELECT count(*) FROM "user" u
WHERE EXISTS (SELECT 1 FROM organisation_member m JOIN role r ON r.id = m.role_id
              WHERE m.user_id = u.id AND m.status = 'active' AND r.key = 'support')
  AND EXISTS (SELECT 1 FROM organisation_member m
              WHERE m.user_id = u.id AND m.status = 'active' AND m.organisation_kind = 'seller')
"""


def test_a_member_of_a_seller_does_not_become_staff(someone, query) -> None:
    done(someone.become_seller())
    refused = someone.become_staff()
    assert refusal(refused) == MUST_LEAVE
    name = "Side" if someone.seller_by == "registering" else "Mama Mboga"
    assert name in refused.json()["error"]["message"]
    assert query(BOTH) == [(0,)]


def test_staff_do_not_become_a_seller(someone, query) -> None:
    done(someone.become_staff())
    refused = someone.become_seller()
    assert refusal(refused) == STAYS_OUT
    assert "staff role" in refused.json()["error"]["message"]
    assert query(BOTH) == [(0,)]


def test_both_at_the_same_moment_leave_one(someone, query, monkeypatch) -> None:
    both_ready, is_staff, names_outside = (
        Barrier(2),
        SqlMemberships.is_staff,
        SqlMemberships.names_outside,
    )

    def after_looking(look):
        def looked(self, user_id):
            found = look(self, user_id)
            with suppress(BrokenBarrierError):
                both_ready.wait(timeout=1)
            return found

        return looked

    monkeypatch.setattr(SqlMemberships, "is_staff", after_looking(is_staff))
    monkeypatch.setattr(SqlMemberships, "names_outside", after_looking(names_outside))
    with ThreadPoolExecutor(2) as pool:
        answers = [pool.submit(someone.become_staff), pool.submit(someone.become_seller)]
        statuses = [answer.result().status_code for answer in answers]
    assert sorted(status < 300 for status in statuses) == [False, True], statuses
    assert set(statuses) <= {200, 201, 403, 409}
    assert query(BOTH) == [(0,)]


def test_who_left_the_seller_can_become_staff(service, admin, seller) -> None:
    someone = Someone(service, admin, seller, "accepting", "accepting")
    joined = done(someone.become_seller())
    assert refusal(someone.become_staff()) == MUST_LEAVE
    path = f"{seller.members}/{joined['id']}/remove"
    done(seller.send("POST", path, {"version": joined["version"]}))
    done(someone.become_staff())


def test_a_rider_of_ours_may_have_a_shop_of_their_own(service, admin, seller) -> None:
    someone = Someone(service, admin, seller, "a new role", "registering")
    done(someone.become_seller())
    assert role_of(admin, someone.phone)["role"] == "rider"


@pytest.fixture
def already_both(service, admin, seller, database, let_in_anyway):
    """People from before this was refused."""

    def make(name: str):
        someone = Someone(service, admin, seller, "accepting", "accepting")
        done(someone.become_staff())
        let_in_anyway(someone.offer["id"])
        with database.cluster.connect_admin(database.name) as connection:
            connection.execute(
                'UPDATE "user" SET full_name = %s WHERE phone = %s', (name, someone.phone)
            )
        return someone

    return make


def test_who_is_both_already_keeps_both_and_an_administrator_sees_it(
    service, admin, seller, already_both
) -> None:
    assert done(admin.get("/staff-conflicts"))["items"] == []
    asha, juma = already_both("Asha"), already_both("Juma")

    first = done(admin.get("/staff-conflicts?limit=1"))
    second = done(admin.get(f"/staff-conflicts?limit=1&cursor={first['next_cursor']}"))
    assert len(first["items"]) == len(second["items"]) == 1
    listed = {item["full_name"]: item for item in first["items"] + second["items"]}
    assert set(listed) == {"Asha", "Juma"}
    assert second["next_cursor"] is None
    found = listed["Asha"]
    assert [item["role"] for item in found["staff_roles"]] == ["support"]
    [business] = found["organisations"]
    assert (business["has_administrator"], business["only_administrator"]) == (True, False)
    assert [(item["name"], item["roles"]) for item in found["organisations"]] == [
        ("Mama Mboga", ["seller_staff"])
    ]
    assert len(asha.person.session()["organisations"]) == 2

    held = role_of(admin, asha.phone)
    body = {
        "organisation_id": admin.organisation_id,
        "member": {"id": held["id"], "version": held["version"]},
        "role": "finance",
        "reason": "Moves to finance",
    }
    assert refusal(admin.send("POST", "/staff-requests", body)) == MUST_LEAVE
    path = f"{admin.members}/{found['staff_roles'][0]['member_id']}/role"
    rider = {"version": found["staff_roles"][0]["version"], "role": "rider"}
    done(admin.send("PUT", path, rider))
    mine = juma.offer["id"]
    done(seller.send("POST", f"{seller.members}/{mine}/remove", {"version": 1}))
    assert done(admin.get("/staff-conflicts"))["items"] == []


def test_only_a_system_administrator_reads_who_is_both(service, admin, seller) -> None:
    for person in (seller, service.join(admin, "operations"), service.join(admin, "support")):
        assert refusal(person.get("/staff-conflicts")) == (403, "missing_permission")
