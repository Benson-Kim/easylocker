import shutil
import socket
import subprocess
import time
from datetime import timedelta

import pytest
from devdb.clock import FrozenClock
from devdb.identity import ADMIN_EMAIL, ADMIN_PHONE, GOOD_PASSWORD, done, refusal
from redis.exceptions import RedisError

from app.features.identity.adapters.rate_limits import (
    LocalRateLimiter,
    SharedRateLimiter,
    connect,
)
from app.features.identity.domain import limits
from app.features.identity.domain.limits import Limit

THREE = Limit("test.three", 3, timedelta(minutes=1))
KEY = b"k" * 32
LIMITED = (429, "too_many_requests")


def tries(limiter, who="someone", count=1, limit=THREE):
    return [limiter.wait_for(limit, who) for _ in range(count)]


def test_a_local_limit_opens_again_as_attempts_grow_old() -> None:
    clock = FrozenClock()
    limiter = LocalRateLimiter(clock)
    assert tries(limiter) == [None]
    clock.advance(timedelta(seconds=30))
    assert tries(limiter, count=3) == [None, None, timedelta(seconds=30)]
    assert tries(limiter, "someone else") == [None]
    clock.advance(timedelta(seconds=30))
    assert tries(limiter, count=2) == [None, timedelta(seconds=30)]


def test_a_refused_attempt_does_not_extend_the_wait() -> None:
    clock = FrozenClock()
    limiter = LocalRateLimiter(clock)
    tries(limiter, count=20)
    clock.advance(timedelta(minutes=1))
    assert tries(limiter) == [None]


def test_the_local_counter_forgets_the_least_recent_when_full() -> None:
    limiter = LocalRateLimiter(FrozenClock(), most_tracked=2)
    tries(limiter, "a", 3)
    tries(limiter, "b", 3)
    assert tries(limiter, "a") != [None]
    tries(limiter, "c")
    assert tries(limiter, "a") != [None]
    assert tries(limiter, "b") == [None]


@pytest.fixture
def redis_server(tmp_path_factory):
    """A private server on a unix socket. It has no port, so it cannot meet another Redis."""
    program = shutil.which("redis-server")
    if program is None:
        pytest.skip("redis-server is not installed")
    folder = tmp_path_factory.mktemp("r")
    address = folder / "r.sock"
    running = []

    def start() -> None:
        running.append(
            subprocess.Popen(  # noqa: S603
                [
                    program,
                    "--port",
                    "0",
                    "--unixsocket",
                    str(address),
                    "--save",
                    "",
                    "--dir",
                    folder,
                ],
                stdout=subprocess.DEVNULL,
            )
        )
        redis = connect(f"unix://{address}")
        ends = time.monotonic() + 10
        while True:
            try:
                redis.ping()
                return
            except RedisError:
                assert time.monotonic() < ends, "redis-server did not start"
                time.sleep(0.02)

    def stop() -> None:
        running[-1].terminate()
        running[-1].wait(10)

    start()
    yield connect(f"unix://{address}"), start, stop
    if running[-1].poll() is None:
        stop()


def test_servers_share_one_count(redis_server) -> None:
    redis, _, _ = redis_server
    clock = FrozenClock()
    first, second = (SharedRateLimiter(redis, clock, KEY) for _ in range(2))
    assert tries(first, count=2) == [None, None]
    clock.advance(timedelta(seconds=20))
    assert tries(second, count=2) == [None, timedelta(seconds=40)]
    clock.advance(timedelta(seconds=40))
    assert tries(first) == [None]


def test_redis_holds_no_readable_contact_and_forgets(redis_server) -> None:
    redis, _, _ = redis_server
    tries(SharedRateLimiter(redis, FrozenClock(), KEY), "+254712000001")
    (key,) = redis.keys("*")
    assert b"712000001" not in key
    assert 0 < redis.pttl(key) <= 60_000


def test_limits_hold_while_redis_is_down_and_are_shared_again_after(redis_server) -> None:
    redis, start, stop = redis_server
    clock = FrozenClock()
    limiter = SharedRateLimiter(redis, clock, KEY)
    assert tries(limiter) == [None]
    stop()
    alone = tries(limiter, count=3)
    assert alone[0] is None
    assert all(alone[1:]), "one attempt: half of three, for each server"
    start()
    assert tries(limiter) != [None], "it rests a few seconds before asking Redis again"
    clock.advance(timedelta(seconds=5))
    assert tries(limiter, count=4)[:3] == [None, None, None]


def test_a_redis_that_never_answers_costs_one_short_wait(tmp_path_factory) -> None:

    path = tmp_path_factory.mktemp("r") / "deaf.sock"
    with socket.socket(socket.AF_UNIX) as deaf:
        deaf.bind(str(path))
        deaf.listen()
        limiter = SharedRateLimiter(connect(f"unix://{path}"), FrozenClock(), KEY)
        began = time.monotonic()
        assert tries(limiter, count=50, limit=Limit("wide", 200, timedelta(minutes=1)))[-1] is None
        assert time.monotonic() - began < 2


def test_passwords_are_limited_for_each_account_with_redis_down(limited, query) -> None:
    allowed = limits.PASSWORDS_PER_ACCOUNT.when_counting_alone().count
    for email in (ADMIN_EMAIL, "nobody@example.test"):
        for _ in range(allowed):
            assert limited.try_password(email, "wrong").status_code == 401
        refused = limited.try_password(email, GOOD_PASSWORD)
        assert refusal(refused) == LIMITED
        assert refused.headers["Retry-After"] == str(15 * 60)
    assert query('SELECT failed_logins FROM "user"') == [(allowed,)]
    limited.clock.advance(timedelta(minutes=15))
    done(limited.try_password(ADMIN_EMAIL, GOOD_PASSWORD))


def test_codes_are_limited_for_each_account_with_redis_down(limited) -> None:
    for _ in range(limits.CODES_TRIED_PER_ACCOUNT.when_counting_alone().count):
        assert limited.try_code(ADMIN_PHONE, "000000").status_code == 401
    assert refusal(limited.try_code("0712 000 001", "000000")) == LIMITED


def test_an_address_is_limited_across_accounts_with_redis_down(limited) -> None:
    allowed = limits.SIGN_INS_PER_ADDRESS.when_counting_alone().count
    for number in range(allowed):
        assert limited.try_code(f"+254713{number:06d}", "000000").status_code == 401
    assert refusal(limited.try_password(ADMIN_EMAIL, GOOD_PASSWORD)) == LIMITED
    limited.clock.advance(timedelta(minutes=5))
    done(limited.try_password(ADMIN_EMAIL, GOOD_PASSWORD))


def test_code_requests_are_spaced_and_limited_with_redis_down(limited, query) -> None:
    assert limited.request_code(ADMIN_PHONE).status_code == 202
    soon = limited.request_code(ADMIN_PHONE)
    assert refusal(soon) == LIMITED
    assert soon.headers["Retry-After"] == "30"
    accepted = 1
    for _ in range(9):
        limited.clock.advance(timedelta(seconds=30))
        accepted += limited.request_code(ADMIN_PHONE).status_code == 202
    assert accepted == limits.CODE_REQUESTS_PER_ACCOUNT.when_counting_alone().count
    assert query("SELECT count(*) FROM outbox") == [(accepted,)]


def test_guessing_the_current_password_is_limited_too(limited) -> None:
    admin = limited.administrator()
    body = {"email": ADMIN_EMAIL, "new_password": "a different long one"}
    answers = [
        admin.send("PUT", "/account/password-sign-in", {**body, "current_password": "wrong"})
        for _ in range(limits.PASSWORDS_PER_ACCOUNT.when_counting_alone().count + 1)
    ]
    assert refusal(answers[-1]) == LIMITED
    assert {answer.status_code for answer in answers[:-1]} == {401}
