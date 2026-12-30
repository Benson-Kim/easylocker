"""What platform staff may do among the people of an organisation that is not theirs."""

import pytest
from devdb.identity import done, refusal

STAYS_OUT = (403, "staff_stay_outside")
RULED = (403, "has_its_own_administrator")
REASON = "Asked for by the owner in writing"


@pytest.fixture
def clerk(service, admin):
    return service.join(admin, "operations")


@pytest.fixture
def unmanaged(admin) -> str:
    """A seller that staff registered, so nobody runs it yet."""
    business = {"name": "Duka Jipya", "legal_type": "business", "phone": "0712345678"}
    return done(admin.send("POST", "/organisations", business))["id"]


@pytest.fixture
def carrier(database, admin) -> str:
    business = {"name": "Mizigo", "legal_type": "business", "phone": "0712345679"}
    carrier_id = done(admin.send("POST", "/organisations", business))["id"]
    with database.cluster.connect_admin(database.name) as connection:
        connection.execute("UPDATE organisation SET kind = 'carrier' WHERE id = %s", (carrier_id,))
    return carrier_id


def members(organisation_id: str) -> str:
    return f"/organisations/{organisation_id}/members"


def invite(person, organisation_id, phone, role="seller_admin", **more):
    body = {"full_name": "Someone", "phone": phone, "role": role, "reason": REASON, **more}
    if body["reason"] is None:
        del body["reason"]
    return person.send("POST", members(organisation_id), body)


def accept(person, invited):
    return person.send("POST", f"/invitations/{invited['id']}/accept")


def test_staff_cannot_add_anyone_to_a_seller_that_has_an_administrator(
    service, admin, clerk, seller
) -> None:
    for staff in (admin, clerk):
        for phone in (staff.phone, service.new_number()):
            assert refusal(invite(staff, seller.organisation_id, phone)) == RULED


def test_staff_cannot_remove_or_demote_a_sellers_people(service, admin, clerk, seller) -> None:
    service.join(seller, "seller_staff")
    service.join(seller, "seller_admin")
    for staff in (admin, clerk):
        for member in done(staff.get(seller.members))["items"]:
            path = f"{seller.members}/{member['id']}"
            change = {"version": member["version"], "reason": REASON}
            assert refusal(staff.send("POST", f"{path}/remove", change)) == RULED
            change["role"] = "rider"
            assert refusal(staff.send("PUT", f"{path}/role", change)) == RULED
    assert len(done(seller.get(seller.members))["items"]) == 3


def test_staff_cannot_put_themselves_or_a_colleague_anywhere(
    service, admin, clerk, unmanaged, carrier
) -> None:
    colleague = service.join(admin, "support")
    for organisation_id, role in ((unmanaged, "seller_admin"), (carrier, "carrier_dispatcher")):
        for phone in (clerk.phone, colleague.phone, admin.phone):
            assert refusal(invite(clerk, organisation_id, phone, role)) == STAYS_OUT
        assert done(clerk.get(members(organisation_id)))["items"] == []


def test_staff_may_bring_in_the_first_administrator_and_then_step_back(
    service, clerk, unmanaged
) -> None:
    phone = service.new_number()
    invited = done(invite(clerk, unmanaged, phone))
    owner = service.sign_in(phone)
    done(accept(owner, invited))
    assert refusal(invite(clerk, unmanaged, service.new_number())) == RULED
    owner.act_for(unmanaged)
    done(invite(owner, unmanaged, service.new_number(), "seller_staff", reason=None))


def test_staff_manage_a_carrier_that_has_no_administrator(service, clerk, carrier, query) -> None:
    invited = done(invite(clerk, carrier, service.new_number(), "carrier_dispatcher"))
    path = f"{members(carrier)}/{invited['id']}"
    changed = done(
        clerk.send("PUT", f"{path}/role", {"version": 1, "role": "rider", "reason": REASON})
    )
    done(clerk.send("POST", f"{path}/remove", {"version": changed["version"], "reason": REASON}))
    entries = query(
        "SELECT action, actor_role, actor_id::text, snapshot->>'reason' FROM audit_entry"  # noqa: S608
        f" WHERE subject_id = '{invited['id']}' ORDER BY subject_version"
    )
    actor = clerk.session()["person"]["id"]
    assert entries == [
        (action, "operations", actor, REASON)
        for action in ("member.invited", "member.role_changed", "member.removed")
    ]


def test_staff_must_give_a_reason(service, clerk, carrier) -> None:
    needed = (422, "reason_required")
    phone = service.new_number()
    assert refusal(invite(clerk, carrier, phone, "rider", reason=None)) == needed
    assert invite(clerk, carrier, phone, "rider", reason="    ").status_code == 422
    invited = done(invite(clerk, carrier, phone, "rider"))
    path = f"{members(carrier)}/{invited['id']}"
    change = {"version": 1, "role": "carrier_dispatcher"}
    assert refusal(clerk.send("PUT", f"{path}/role", change)) == needed
    assert refusal(clerk.send("POST", f"{path}/remove", {"version": 1})) == needed


def test_a_friend_inside_cannot_let_staff_in(service, clerk, unmanaged, seller) -> None:
    phone = service.new_number()
    invited = done(invite(clerk, unmanaged, phone))
    friend = service.sign_in(phone)
    done(accept(friend, invited))
    friend.act_for(unmanaged)
    for inside in (friend, seller):
        back = done(invite(inside, inside.organisation_id, clerk.phone, reason=None))
        assert back["status"] == "invited"
        assert refusal(accept(clerk, back)) == STAYS_OUT
        choice = {"organisation_id": inside.organisation_id}
        switched = clerk.send("PUT", "/session/organisation", choice)
        assert refusal(switched) == (404, "not_a_member")


def test_staff_who_may_not_register_for_others_cannot_register_a_seller_of_their_own(
    service, admin, query
) -> None:
    support = service.join(admin, "support")
    business = {"name": "Side", "legal_type": "business", "phone": "0712345670"}
    assert refusal(support.send("POST", "/organisations", business)) == STAYS_OUT
    assert query("SELECT count(*) FROM organisation WHERE kind = 'seller'") == [(0,)]
