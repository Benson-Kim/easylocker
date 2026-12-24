from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

from devdb.identity import ADMIN_PHONE, done, refusal

NOT_FOUND = (404, "not_found")


def invite(person, phone, role, *, name="Typed Name", key=None):
    body = {"full_name": name, "phone": phone, "role": role}
    return person.send("POST", person.members, body, key=key)


def member_of(person, phone=None):
    phone = phone or person.phone
    items = done(person.get(person.members))["items"]
    return next(item for item in items if item["phone"] == phone)


def change_role(person, member, role, *, version=None):
    path = f"{person.members}/{member['id']}/role"
    return person.send("PUT", path, {"version": version or member["version"], "role": role})


def remove(person, member, *, version=None):
    path = f"{person.members}/{member['id']}/remove"
    return person.send("POST", path, {"version": version or member["version"]})


def test_an_invited_person_joins_when_they_accept(service, seller) -> None:
    phone = service.new_number()
    invited = done(invite(seller, phone, "seller_staff"))
    assert (invited["status"], invited["full_name"]) == ("invited", "Typed Name")

    person = service.sign_in(phone)
    session = person.session()
    assert (session["organisations"], session["permissions"]) == ([], [])
    (invitation,) = session["invitations"]
    assert invitation["role"] == "seller_staff"
    assert person.get(seller.organisation).status_code == 403

    accepted = done(person.send("POST", f"/invitations/{invitation['id']}/accept"))
    assert accepted["status"] == "active"
    done(person.act_for(seller.organisation_id).get(seller.organisation))


def test_the_inviter_learns_nothing_about_the_account_before_consent(service, seller) -> None:
    known = done(invite(seller, ADMIN_PHONE, "seller_staff"))
    unknown = done(invite(seller, service.new_number(), "seller_staff"))
    hidden = {"id", "user_id", "phone", "as_of"}
    assert {k: v for k, v in known.items() if k not in hidden} == {
        k: v for k, v in unknown.items() if k not in hidden
    }
    assert "Root Admin" not in seller.get(seller.members).text

    withdrawn = remove(seller, known)
    assert done(withdrawn)["status"] == "removed"
    assert "Root Admin" not in withdrawn.text


def test_a_declined_invitation_still_tells_the_inviter_nothing(service, seller, admin) -> None:
    invited = done(invite(seller, ADMIN_PHONE, "seller_staff"))
    done(admin.send("POST", f"/invitations/{invited['id']}/decline"))
    late = remove(seller, invited)
    assert late.status_code == 409
    assert "Root Admin" not in late.text
    assert done(invite(seller, ADMIN_PHONE, "seller_staff"))["id"] == invited["id"]


def test_an_invitation_is_only_for_the_person_invited(service, seller, rival) -> None:
    invited = done(invite(seller, service.new_number(), "seller_admin"))
    for person in (rival, seller):
        for answer in ("accept", "decline"):
            path = f"/invitations/{invited['id']}/{answer}"
            assert refusal(person.send("POST", path)) == NOT_FOUND


def test_an_invitation_is_answered_once(service, seller) -> None:
    invited = done(invite(seller, service.new_number(), "seller_staff"))
    person = service.sign_in(invited["phone"])
    path = f"/invitations/{invited['id']}"
    done(person.send("POST", f"{path}/decline"))
    assert refusal(person.send("POST", f"{path}/accept")) == (409, "invitation_answered")


def test_a_person_holds_each_role_once_in_an_organisation(service, seller) -> None:
    helper = service.join(seller, "seller_staff")
    assert refusal(invite(seller, helper.phone, "seller_staff")) == (409, "already_a_member")
    assert done(invite(seller, helper.phone, "rider"))["status"] == "active"
    held = [
        item["role"]
        for item in done(seller.get(seller.members))["items"]
        if item["phone"] == helper.phone
    ]
    assert sorted(held) == ["rider", "seller_staff"]


def test_a_repeated_invitation_is_one_invitation(service, seller, query) -> None:
    phone, key = service.new_number(), uuid4().hex
    first, repeat = (invite(seller, phone, "rider", key=key) for _ in range(2))
    assert repeat.headers["Idempotency-Replayed"] == "true"
    assert done(first)["id"] == done(repeat)["id"]
    assert phone not in str(query("SELECT row_to_json(t)::text FROM idempotency_record t"))


def test_one_new_number_invited_twice_at_once_is_one_person(service, seller, rival) -> None:
    phone = service.new_number()
    with ThreadPoolExecutor(2) as pool:
        answers = list(pool.map(lambda person: invite(person, phone, "rider"), (seller, rival)))
    assert len({done(answer)["user_id"] for answer in answers}) == 1


def test_a_changed_role_applies_to_the_next_request(service, seller) -> None:
    helper = service.join(seller, "seller_staff")
    assert helper.get(seller.members).status_code == 403
    changed = done(change_role(seller, member_of(seller, helper.phone), "seller_admin"))
    assert (changed["role"], changed["version"]) == ("seller_admin", 3)
    done(helper.get(seller.members))


def test_a_role_held_before_is_taken_up_again(service, seller) -> None:
    helper = service.join(seller, "seller_staff")
    first = done(change_role(seller, member_of(seller, helper.phone), "rider"))
    done(invite(seller, helper.phone, "seller_staff"))
    staff = next(
        item for item in done(seller.get(seller.members))["items"] if item["role"] == "seller_staff"
    )
    done(remove(seller, staff))
    again = done(change_role(seller, first, "seller_staff"))
    assert (again["id"], again["status"]) == (staff["id"], "active")
    (held,) = helper.session()["organisations"]
    assert held["roles"] == ["seller_staff"]


def test_a_removed_member_loses_access_at_once(service, seller) -> None:
    helper = service.join(seller, "seller_staff")
    done(remove(seller, member_of(seller, helper.phone)))
    assert helper.get(seller.organisation).status_code == 403
    session = helper.session()
    assert (session["active_organisation_id"], session["permissions"]) == (None, [])


def test_an_old_member_version_is_refused(service, seller) -> None:
    helper = service.join(seller, "seller_staff")
    member = member_of(seller, helper.phone)
    done(change_role(seller, member, "rider"))
    for stale in (change_role(seller, member, "seller_admin"), remove(seller, member)):
        assert refusal(stale) == (409, "stale_version")
        assert stale.json()["error"]["clash"]["values"]["role"] == "rider"


def test_the_last_administrator_stays(service, seller, admin) -> None:
    owner = member_of(seller)
    assert refusal(remove(seller, owner)) == (409, "last_administrator")
    assert refusal(change_role(seller, owner, "seller_staff")) == (409, "last_administrator")
    assert refusal(remove(admin, member_of(admin))) == (409, "last_administrator")

    invited = done(invite(seller, service.new_number(), "seller_admin"))
    assert refusal(remove(seller, owner)) == (409, "last_administrator")
    second = service.sign_in(invited["phone"])
    done(second.send("POST", f"/invitations/{invited['id']}/accept"))
    done(remove(seller, owner))


def test_two_administrators_cannot_remove_each_other_at_once(service, seller) -> None:
    other = service.join(seller, "seller_admin")
    pairs = [
        (seller, member_of(seller, other.phone)),
        (other, member_of(seller, seller.phone)),
    ]
    with ThreadPoolExecutor(2) as pool:
        answers = list(pool.map(lambda pair: remove(*pair), pairs))
    statuses = sorted(answer.status_code for answer in answers)
    assert statuses[0] == 200
    assert statuses[1] in {403, 404, 409}


def test_another_organisations_member_cannot_be_reached_through_ones_own(
    service, seller, rival
) -> None:
    theirs = member_of(rival)
    assert refusal(change_role(seller, theirs, "seller_staff")) == NOT_FOUND
    assert refusal(remove(seller, theirs)) == NOT_FOUND
    assert member_of(rival) == theirs


def test_a_seller_cannot_give_a_role_of_another_kind(service, seller) -> None:
    helper = service.join(seller, "seller_staff")
    member = member_of(seller, helper.phone)
    for role in ("system_admin", "operations", "point_staff", "carrier_dispatcher"):
        for response in (
            invite(seller, service.new_number(), role),
            change_role(seller, member, role),
        ):
            assert refusal(response) == (422, "role_not_available")


def test_operations_staff_cannot_make_themselves_administrator(service, admin, seller) -> None:
    clerk = service.join(admin, "operations")
    own = member_of(admin, clerk.phone)
    attempts = [
        invite(clerk, clerk.phone, "system_admin"),
        change_role(clerk, own, "system_admin"),
        remove(clerk, member_of(admin)),
    ]
    for response in attempts:
        assert refusal(response) == (403, "missing_permission")
        assert response.json()["error"]["given_by_role"] == "system_admin"
    clerk.organisation_id = seller.organisation_id
    done(invite(clerk, service.new_number(), "seller_staff"))


def test_invitations_and_role_changes_take_no_other_field(service, seller) -> None:
    person = {"full_name": "A", "phone": service.new_number(), "role": "rider"}
    change = {"version": 1, "role": "seller_admin"}
    own_role = f"{seller.members}/{member_of(seller)['id']}/role"
    for field in ("status", "user_id", "organisation_id", "kyc_level", "id"):
        sent = {field: "active"}
        assert seller.send("POST", seller.members, person | sent).status_code == 422, field
        assert seller.send("PUT", own_role, change | sent).status_code == 422, field


def test_members_are_listed_in_pages(service, seller) -> None:
    for _ in range(4):
        done(invite(seller, service.new_number(), "rider"))
    seen, cursor = [], ""
    for _ in range(3):
        page = done(seller.get(f"{seller.members}?limit=2{cursor}"))
        seen += [item["id"] for item in page["items"]]
        cursor = f"&cursor={page['next_cursor']}"
    assert len(seen) == len(set(seen)) == 5
    assert page["next_cursor"] is None
