from dataclasses import replace
from datetime import timedelta
from decimal import Decimal
from uuid import uuid4

import pytest
from devdb.limits import NoLimits
from devdb.written import without_random

from app.features.access_grants.commands.throttle import SENDS_PER_PARCEL, SENDS_PER_PERSON
from app.features.parcels.domain.money import Money


class SmallLimits:
    """Counts in memory, with the limits the feature asks for."""

    def __init__(self) -> None:
        self.counted: dict[tuple[str, str], int] = {}

    def wait_for(self, limit, who):
        key = (limit.name, who)
        self.counted[key] = self.counted.get(key, 0) + 1
        return timedelta(minutes=5) if self.counted[key] > limit.count else None

    def wait_left(self, limit, who):
        return None

    def see(self, limits, who, what):
        return NoLimits().see(limits, who, what)


@pytest.fixture
def limiter() -> SmallLimits:
    return SmallLimits()


@pytest.fixture
def waiting(parcel, codes):
    record = parcel("AT_POINT")
    codes.follow(record)
    codes.deliver()
    return record


@pytest.fixture
def ready(parcel, codes):
    record = parcel("READY")
    codes.follow(record)
    codes.deliver()
    return record


def refusal(response) -> tuple[int, str]:
    return response.status_code, response.json()["error"]["code"]


def test_support_sees_the_standing_of_codes_and_never_a_code(waiting, codes, staff, query) -> None:
    row = codes.live(waiting, "handover")
    response = staff("support").get(f"/parcels/{waiting.id}/access-grants")

    (item,) = response.json()["items"]
    assert (item["purpose"], item["held_by"], item["status"]) == (
        "handover",
        "recipient",
        "issued",
    )
    assert row.verifier.hex() not in response.text
    for secret in (codes.code_of(row), "5678"):
        assert secret not in without_random(response.text)
    assert query("SELECT actor_kind FROM audit_entry WHERE action = 'access_grants.listed'") == [
        ("person",)
    ]


def test_an_overdue_code_is_shown_as_expired(waiting, staff, clock) -> None:
    clock.advance(timedelta(hours=80))
    page = staff("support").get(f"/parcels/{waiting.id}/access-grants").json()
    assert page["items"][0]["status"] == "expired"


def test_same_code_on_resend(waiting, codes, staff, inbox, query) -> None:
    row, support = codes.live(waiting, "handover"), staff("support")
    path = f"/access-grants/{row.id}/resend"
    key = uuid4().hex
    for _ in range(2):
        response = support.send("POST", path, {"reason": "not_received"}, key=key)
        assert response.status_code == 200
    codes.deliver()

    first, *others = set(inbox.codes)
    assert (first, others) == (codes.code_of(row), [])
    assert first not in without_random(response.text)
    resent = query(
        "SELECT actor_id::text, snapshot->>'reason' FROM audit_entry"
        " WHERE action = 'access_grant.resent'"
    )
    assert resent == [(support.user_id, "not_received")]


def test_a_replacement_ends_the_old_code(waiting, codes, staff, inbox) -> None:
    old = codes.live(waiting, "handover")
    old_code = codes.code_of(old)
    body = {"version": old.version, "reason": "seen_by_others"}
    response = staff("operations").send("POST", f"/access-grants/{old.id}/replace", body)
    assert response.status_code == 201, response.text
    codes.deliver()

    new = codes.live(waiting, "handover")
    assert (response.json()["id"], response.json()["generation"]) == (str(new.id), 2)
    assert inbox.codes[-1] == codes.code_of(new) != old_code
    assert new.id != old.id
    assert codes.redeem(old, old_code).reason == "revoked"
    assert codes.redeem(new, codes.code_of(new)).accepted


def test_stale_write_409(waiting, codes, staff) -> None:
    old, support = codes.live(waiting, "handover"), staff("support")
    codes.redeem(old, "000000")
    body = {"version": old.version, "reason": "not_working"}
    response = support.send("POST", f"/access-grants/{old.id}/replace", body)

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "stale_version"
    assert len(codes.rows(waiting)) == 1


def test_a_locked_code_can_be_replaced_by_a_person(waiting, codes, staff) -> None:
    row = codes.live(waiting, "handover")
    for _ in range(5):
        codes.redeem(row, "000000")
    body = {"version": codes.rows(waiting)[0].version, "reason": "locked_out"}
    path = f"/access-grants/{row.id}"

    assert refusal(staff("support").send("POST", f"{path}/resend", {"reason": "lost"})) == (
        409,
        "grant_not_live",
    )
    assert staff("support").send("POST", f"{path}/replace", body).status_code == 201
    assert codes.live(waiting, "handover").generation == 2


def test_a_used_code_is_not_replaced(waiting, codes, staff) -> None:
    row = codes.live(waiting, "handover")
    codes.redeem(row, codes.code_of(row))
    body = {"version": 2, "reason": "not_working"}

    response = staff("support").send("POST", f"/access-grants/{row.id}/replace", body)
    assert response.status_code == 409
    assert len(codes.rows(waiting)) == 1


def replacement(row, **changes):
    return {"version": row.version, "reason": "not_working", **changes}


@pytest.fixture
def replaced(limiter, clock):
    """Asks for another code, an hour after anyone asked before."""

    def ask(person, row, **changes):
        clock.advance(timedelta(hours=1))
        limiter.counted.clear()
        path = f"/access-grants/{row.id}/replace"
        return person.send("POST", path, replacement(row, **changes))

    return ask


@pytest.fixture
def guessed(codes, replaced, staff):
    """Five codes of one hand-off, each with a wrong try. Returns the last."""

    def guess(record):
        for number in range(5):
            codes.redeem(codes.live(record, "handover"), "000000")
            row = codes.live(record, "handover")
            if number < 4:
                assert replaced(staff("support"), row).status_code == 201
        return row

    return guess


def test_codes_nobody_tried_do_not_count(waiting, codes, staff, replaced) -> None:
    for _ in range(7):
        row = codes.live(waiting, "handover")
        assert replaced(staff("support"), row).status_code == 201


def test_after_the_last_code_support_checks_the_person_for_each_one_more(
    waiting, codes, staff, replaced, guessed, query
) -> None:
    last, support = guessed(waiting), staff("support")

    assert refusal(replaced(support, last)) == (409, "too_many_codes")
    assert codes.live(waiting, "handover").id == last.id
    assert replaced(support, last, person_checked=True).status_code == 201

    extra = codes.live(waiting, "handover")
    assert extra.generation == 6
    codes.redeem(extra, "000000")
    tried = codes.live(waiting, "handover")
    assert refusal(replaced(support, tried)) == (409, "too_many_codes")
    checked = query(
        "SELECT actor_id::text FROM audit_entry WHERE action = 'access_grant.replaced'"
        " AND (snapshot->>'person_checked')::boolean"
    )
    assert checked == [(support.user_id,)]


@pytest.fixture
def people(staff, query, database, clock):
    """Members of staff who exist in the database, because an approval names them."""

    def join(role):
        person = staff(role)
        with database.cluster.connect_admin(database.name) as connection:
            connection.execute(
                'INSERT INTO "user" (id, email, full_name, status, failed_logins, version,'
                " created_at, updated_at) VALUES (%s, %s, 'Test', 'active', 0, 1, now(), now())",
                [person.user_id, f"{person.user_id}@example.test"],
            )
        return person

    return join


@pytest.mark.parametrize("value", [Decimal("5000.01"), None])
def test_one_more_code_for_goods_of_value_takes_two_people(
    parcel, codes, moved, people, replaced, guessed, value
) -> None:
    record = parcel("AT_POINT")
    declared = Money(value, "KES") if value else None
    record = moved(record, contents=replace(record.contents, declared_value=declared))
    last = guessed(record)
    first, second, third = people("support"), people("operations"), people("support")
    asked = {"kind": "extra_code", "subject_id": str(last.id), "reason": "Seen the ID card"}

    assert refusal(replaced(first, last, person_checked=True)) == (409, "second_person_needed")
    approval = first.send("POST", "/approvals", asked).json()
    alone = first.send("POST", f"/approvals/{approval['id']}/approve", {"version": 1})
    assert refusal(alone) == (403, "second_person_needed")
    step = {"person_checked": True, "approval_id": approval["id"]}
    assert refusal(replaced(first, last, **step)) == (409, "approval_needed")
    agreed = second.send("POST", f"/approvals/{approval['id']}/approve", {"version": 1})
    assert (agreed.status_code, agreed.json()["status"]) == (200, "approved")
    assert refusal(replaced(third, last, **step)) == (403, "not_an_approver")
    assert refusal(replaced(first, last, approval_id=approval["id"])) == (409, "too_many_codes")

    assert replaced(first, last, **step).status_code == 201

    codes.redeem(codes.live(record, "handover"), "000000")
    extra = codes.live(record, "handover")
    assert refusal(replaced(first, extra, **step)) == (409, "approval_needed")


def test_the_value_that_takes_two_people_is_a_setting(
    waiting, codes, staff, people, replaced, guessed
) -> None:
    last = guessed(waiting)
    name = "grants.second_person_above_value"
    body = {"name": name, "version": 0, "value": "2999.00", "reason": "Too many go out"}
    asked = people("operations").send("POST", "/setting-requests", body)
    path = f"/setting-requests/{asked.json()['id']}/approve"
    agreed = people("operations").send("POST", path, {"version": 1})
    assert agreed.status_code == 200, agreed.text

    answer = replaced(staff("support"), last, person_checked=True)
    assert refusal(answer) == (409, "second_person_needed")


def test_sending_again_is_limited_for_a_parcel(waiting, codes, staff) -> None:
    path = f"/access-grants/{codes.live(waiting, 'handover').id}/resend"
    answers = [
        staff("support").send("POST", path, {"reason": "not_received"}).status_code
        for _ in range(SENDS_PER_PARCEL.count + 1)
    ]
    assert answers == [200] * SENDS_PER_PARCEL.count + [429]


def test_sending_again_is_limited_for_a_person(parcel, codes, staff) -> None:
    support, answers = staff("support"), []
    while len(answers) <= SENDS_PER_PERSON.count:
        record = parcel("AT_POINT")
        codes.follow(record)
        path = f"/access-grants/{codes.live(record, 'handover').id}/resend"
        for _ in range(4):
            answers.append(support.send("POST", path, {"reason": "lost"}).status_code)
    assert answers.index(429) == SENDS_PER_PERSON.count


def test_a_seller_has_the_collect_code_sent_to_themselves(ready, seller, codes, inbox) -> None:
    row = codes.live(ready, "collect")
    response = seller.send("POST", f"/parcels/{ready.id}/collect-code/resend")
    assert response.status_code == 200, response.text
    codes.deliver()

    assert set(response.json()) == {"parcel_id", "expires_at"}
    assert codes.code_of(row) not in without_random(response.text)
    assert set(inbox.codes) == {codes.code_of(row)}
    assert {str(message.holder.id) for _, message in inbox.messages} == {seller.organisation_id}


def test_a_seller_never_reaches_the_recipients_code(waiting, seller, codes, inbox) -> None:
    row = codes.live(waiting, "handover")
    code, sent = codes.code_of(row), len(inbox.messages)
    asked = [
        seller.send("POST", f"/parcels/{waiting.id}/collect-code/resend"),
        seller.send("POST", f"/access-grants/{row.id}/resend", {"reason": "lost"}),
        seller.send(
            "POST", f"/access-grants/{row.id}/replace", {"version": 1, "reason": "not_working"}
        ),
        seller.get(f"/parcels/{waiting.id}/access-grants"),
    ]
    shown = [seller.get(f"/parcels/{waiting.id}"), seller.get("/parcels")]
    codes.deliver()

    assert [response.status_code for response in asked] == [409, 403, 403, 403]
    assert all(code not in without_random(response.text) for response in asked + shown)
    assert len(inbox.messages) == sent
    assert codes.live(waiting, "handover").id == row.id


def test_cross_organisation_matrix(ready, rival, codes, staff, inbox) -> None:
    sent = len(inbox.messages)
    foreign = rival.send("POST", f"/parcels/{ready.id}/collect-code/resend")
    unknown = rival.send("POST", f"/parcels/{uuid4()}/collect-code/resend")
    codes.deliver()

    assert refusal(foreign) == refusal(unknown) == (404, "not_found")
    assert len(inbox.messages) == sent


def test_an_unknown_grant_is_not_found(staff) -> None:
    support = staff("support")
    body = {"version": 1, "reason": "not_working"}
    answers = [
        support.send("POST", f"/access-grants/{uuid4()}/resend", {"reason": "lost"}),
        support.send("POST", f"/access-grants/{uuid4()}/replace", body),
        support.get(f"/parcels/{uuid4()}/access-grants"),
    ]
    assert [response.status_code for response in answers] == [404] * 3


@pytest.mark.parametrize("extra", ["code", "holder_id", "phone", "note", "purpose"])
def test_nobody_chooses_the_code_or_where_it_goes(waiting, codes, staff, extra) -> None:
    path = f"/access-grants/{codes.live(waiting, 'handover').id}"
    body = {"reason": "lost", extra: "123456"}
    assert staff("support").send("POST", f"{path}/resend", body).status_code == 422


@pytest.mark.parametrize("role", ["finance", "maintenance", "seller_staff", "rider"])
def test_other_roles_do_not_manage_codes(waiting, codes, staff, role) -> None:
    path = f"/access-grants/{codes.live(waiting, 'handover').id}/resend"
    assert staff(role).send("POST", path, {"reason": "lost"}).status_code == 403
