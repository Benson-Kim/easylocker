from datetime import timedelta

import pytest
from devdb.identity import ADMIN_PHONE, GOOD_PASSWORD, Service, done
from devdb.post import Post

from app.features.messages.domain.failure import Failure
from app.features.messages.domain.message import NoAnswer, Refused


@pytest.fixture
def post(service: Service, member) -> Post:
    """What was written while the member joined is out of the way."""
    post = Post(service)
    post.work()
    post.arrive()
    post.clear()
    return post


def code_in(text: str) -> str:
    return text.split(" ")[0]


def test_the_event_carries_no_code_and_no_number(service, query) -> None:
    done(service.request_code(ADMIN_PHONE))
    ((payload,),) = query("SELECT payload FROM outbox")
    assert set(payload) == {"requested_at"}
    assert query("SELECT count(*) FROM login_code") == [(0,)]


def test_a_code_arrives_and_signs_the_person_in(service, member, post, query) -> None:
    done(service.request_code(member.phone))
    post.work()
    [message] = post.one.taken
    assert message.to == member.phone
    code = code_in(message.text)
    kept = str(query("SELECT * FROM message")) + str(query("SELECT * FROM login_code"))
    assert code not in kept
    done(service.try_code(member.phone, code))


@pytest.mark.parametrize("first", [NoAnswer(), Refused(Failure.NO_CREDIT)])
def test_a_second_provider_sends_the_same_code(service, member, post, query, first) -> None:
    post.one.script = [first]
    before = query("SELECT count(*) FROM login_code")[0][0]
    done(service.request_code(member.phone))
    post.work()
    codes = {code_in(message.text) for message in post.taken}
    assert len(post.two.taken) == 1
    assert len(codes) == 1
    assert query("SELECT count(*) FROM login_code") == [(before + 1,)]
    done(service.try_code(member.phone, codes.pop()))


def test_a_silent_first_provider_costs_a_minute_and_a_half(service, member, post) -> None:
    done(service.request_code(member.phone))
    post.work()
    post.after(seconds=90)
    assert post.two.texts == post.one.texts
    done(service.try_code(member.phone, code_in(post.two.texts[0])))


def test_a_used_code_is_not_sent_again(service, member, post, query) -> None:
    done(service.request_code(member.phone))
    post.work()
    done(service.try_code(member.phone, code_in(post.one.texts[0])))
    post.after(seconds=90)
    assert post.two.taken == []


def test_a_newer_code_ends_the_older_message(service, member, post) -> None:
    for _ in range(2):
        done(service.request_code(member.phone))
        post.work()
        service.clock.advance(timedelta(seconds=60))
    old, new = (code_in(text) for text in post.one.texts)
    post.after(seconds=60)
    assert [code_in(text) for text in post.two.texts] == [new]
    assert old != new


def test_a_code_nobody_waits_for_is_not_sent(service, post, query) -> None:
    before = query("SELECT count(*) FROM login_code")
    done(service.request_code(ADMIN_PHONE))
    service.clock.advance(timedelta(minutes=10))
    post.work()
    assert post.taken == []
    assert query("SELECT count(*) FROM login_code") == before
    assert ("withdrawn", "not_needed") in query("SELECT status, unsent FROM message")


def test_a_change_of_password_is_told_at_night_as_well(service, member, post) -> None:
    service.clock.advance(timedelta(hours=11))
    body = {
        "email": "new@example.test",
        "current_password": GOOD_PASSWORD,
        "new_password": "another good battery",
    }
    done(member.send("PUT", "/account/password-sign-in", body))
    post.work()
    assert [message.to for message in post.taken] == [member.phone]
    assert "password were" in post.taken[0].text
