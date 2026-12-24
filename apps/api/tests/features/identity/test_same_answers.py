"""Answers and timing that must not show who or what is already registered."""

import threading
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch
from uuid import uuid4

import pytest
from argon2 import PasswordHasher
from devdb.identity import ADMIN_EMAIL, GOOD_PASSWORD, done, refusal

from app.features.identity.adapters.secrets import KeyedCodes
from app.features.identity.domain import limits
from app.features.identity.domain.notices import Notice

KRA_PIN = {"kind": "KRA_PIN", "value": "P051234567X"}
FREE_PIN = {"kind": "KRA_PIN", "value": "P059876543Z"}
LIMITED = (429, "too_many_requests")
NEW_PASSWORD = "a different long one"  # noqa: S105


def meet(tool, name: str, attempt, parties: int = 2, wait: float = 2.0) -> bool:
    """Whether attempts made together are inside the tool at the same moment."""
    barrier, met = threading.Barrier(parties, timeout=wait), []
    original = getattr(tool, name)

    def together(*args, **options):
        try:
            barrier.wait()
            met.append(True)
        except threading.BrokenBarrierError:
            met.append(False)
        return original(*args, **options)

    with patch.object(tool, name, together), ThreadPoolExecutor(parties) as pool:
        for answer in [pool.submit(attempt) for _ in range(parties)]:
            assert answer.result().status_code == 401
    return all(met)


def test_parallel_passwords_do_not_queue_behind_a_known_account(service, member) -> None:
    for email in (member.email, "nobody@example.test"):
        assert meet(PasswordHasher, "verify", lambda email=email: service.try_password(email, "x"))


def test_parallel_codes_queue_alike_for_known_and_unknown_numbers(service, member) -> None:
    service.code_for(member.phone)
    met = [
        meet(KeyedCodes, "matches", lambda phone=phone: service.try_code(phone, "12345x"), wait=0.5)
        for phone in (member.phone, "+254712999999")
    ]
    assert met == [False, False]


def business(**changes):
    return {"name": "Duka", "legal_type": "business", "phone": "0712 345 678", **changes}


def without_ids(response):
    own = {"id", "code", "tax_id_masked"}
    body = {name: value for name, value in response.json().items() if name not in own}
    return response.status_code, body


def test_a_claimed_tax_number_gets_the_same_answer_as_a_free_one(seller, rival, query) -> None:
    done(rival.send("PATCH", rival.organisation, {"version": 1, "tax_id": KRA_PIN}))
    free = seller.send("PATCH", seller.organisation, {"version": 1, "tax_id": FREE_PIN})
    claimed = seller.send("PATCH", seller.organisation, {"version": 2, "tax_id": KRA_PIN})
    assert without_ids(free)[0] == without_ids(claimed)[0] == 200
    assert done(claimed)["tax_id_masked"] == "••••••••67X"
    noted = query(
        "SELECT snapshot->'also_claimed' FROM audit_entry WHERE action = 'organisation.revised'"  # noqa: S608
        f" AND subject_id = '{seller.organisation_id}' ORDER BY subject_version"
    )
    assert noted == [(False,), (True,)]


def test_registering_with_a_claimed_tax_number_looks_like_any_registration(service, admin) -> None:
    done(admin.send("POST", "/organisations", business(tax_id=KRA_PIN)))
    answers = [
        admin.send("POST", "/organisations", business(tax_id=pin)) for pin in (KRA_PIN, FREE_PIN)
    ]
    assert without_ids(answers[0]) == without_ids(answers[1])
    assert answers[0].status_code == 201


def set_password(person, email, **more):
    body = {"email": email, "new_password": NEW_PASSWORD, **more}
    return person.send("PUT", "/account/password-sign-in", body)


def test_a_taken_email_gets_the_same_answer_and_only_the_phone_tells(service, member) -> None:
    answers = {}
    for email, notice in (
        (ADMIN_EMAIL, Notice.EMAIL_NOT_ACCEPTED),
        ("free@example.test", Notice.PASSWORD_CHANGED),
    ):
        done(member.send("POST", "/session/sign-out-everywhere"))
        member = service.sign_in(member.phone)
        service.phone.notices.clear()
        answers[email] = set_password(member, email)
        assert refusal(member.get("/session")) == (401, "unauthenticated")
        service.deliver_codes()
        assert service.phone.notices == [(member.phone, notice)]
        member = service.sign_in(member.phone)
    taken, free = answers.values()
    assert (taken.status_code, taken.json()) == (free.status_code, free.json())


def test_a_taken_email_changes_neither_account(service, member) -> None:
    done(set_password(service.sign_in(member.phone), ADMIN_EMAIL))
    done(service.try_password(member.email, GOOD_PASSWORD))
    service.staff_code(ADMIN_EMAIL)


def test_one_free_email_claimed_twice_at_once_has_one_owner(service, admin, query) -> None:
    people = [service.sign_in(service.member(admin).phone) for _ in range(2)]
    with ThreadPoolExecutor(2) as pool:
        answers = list(pool.map(lambda person: set_password(person, "same@example.test"), people))
    assert [answer.status_code for answer in answers] == [200, 200]
    owners = "SELECT count(*) FROM \"user\" WHERE email = 'same@example.test'"
    assert query(owners) == [(1,)]


def test_password_changes_are_counted_without_a_current_password(service, member) -> None:
    person = service.sign_in(member.phone)
    service.count_everything()
    for number in range(limits.PASSWORD_CHANGES_PER_PERSON.count):
        body = {"email": f"try{number}@example.test", "new_password": "short"}
        assert person.send("PUT", "/account/password-sign-in", body).status_code == 422
    assert refusal(set_password(person, "one-more@example.test")) == LIMITED


def test_guessing_the_current_password_is_limited(service, admin) -> None:
    service.count_everything()
    answers = [set_password(admin, ADMIN_EMAIL, current_password=NEW_PASSWORD) for _ in range(11)]
    assert [answer.status_code for answer in answers] == [401] * 10 + [429]


def invite(person, phone, **options):
    body = {"full_name": "Someone", "phone": phone, "role": "rider"}
    return person.send("POST", person.members, body, **options)


def test_a_seller_awaiting_approval_invites_few(service, seller) -> None:
    other = service.join(seller, "seller_admin")
    service.count_everything()
    key, first = uuid4().hex, service.new_number()
    for _ in range(3):
        done(invite(seller, first, key=key))
    for number in range(9):
        done(invite((seller, other)[number % 2], service.new_number()))
    for person in (seller, other):
        assert refusal(invite(person, service.new_number())) == LIMITED


class Noted:
    def __init__(self) -> None:
        self.asked = []

    def wait_for(self, limit, who):
        self.asked.append((limit, who))


@pytest.mark.parametrize("status", ["pending", "active"])
def test_invitations_count_for_the_inviter_and_the_organisation(
    service, seller, database, status, monkeypatch
) -> None:
    with database.cluster.connect_admin(database.name) as connection:
        connection.execute("UPDATE organisation SET status = %s WHERE kind = 'seller'", (status,))
    noted = Noted()
    monkeypatch.setattr(
        "devdb.identity.NoLimits.wait_for", lambda _, *asked: noted.wait_for(*asked)
    )
    person_id = seller.session()["person"]["id"]
    done(invite(seller, service.new_number()))
    own = {
        "pending": limits.INVITATIONS_BEFORE_APPROVAL,
        "active": limits.INVITATIONS_PER_ORGANISATION,
    }
    assert noted.asked == [
        (limits.INVITATIONS_PER_PERSON, person_id),
        (own[status], seller.organisation_id),
    ]


def test_one_person_registers_few_sellers(service, member) -> None:
    service.count_everything()
    answers = [member.send("POST", "/organisations", business()) for _ in range(6)]
    assert [answer.status_code for answer in answers] == [201] * 5 + [429]
