import socket
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

import pytest
from devdb.clock import FrozenClock

from app.shared.limits import Limit
from app.shared.rate_limits import LocalRateLimiter, SharedRateLimiter, connect

THREE = Limit("test.three", 3, timedelta(minutes=1))
KEY = b"k" * 32
HOUR = timedelta(hours=1)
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


def test_servers_share_one_count(redis_server) -> None:
    redis, _, _ = redis_server
    clock = FrozenClock()
    first, second = (SharedRateLimiter(redis, clock, KEY) for _ in range(2))
    assert tries(first, count=2) == [None, None]
    clock.advance(timedelta(seconds=20))
    assert tries(second, count=2) == [None, timedelta(seconds=40)]
    clock.advance(timedelta(seconds=40))
    assert tries(first) == [None]


HOUR_AND_DAY = [Limit("test.seen", 3, timedelta(hours=1)), Limit("test.seen", 5, timedelta(days=1))]


@pytest.fixture(params=["here", "shared"])
def two_servers(request):
    """Two that count together: one program, or two with one Redis."""
    clock = FrozenClock()
    if request.param == "here":
        limiter = LocalRateLimiter(clock)
        return clock, limiter, limiter
    redis, _, _ = request.getfixturevalue("redis_server")
    return clock, SharedRateLimiter(redis, clock, KEY), SharedRateLimiter(redis, clock, KEY)


def test_different_things_are_counted_all_or_none(two_servers) -> None:
    clock, first, second = two_servers

    def see(limiter, *what, who="me"):
        found = limiter.see(HOUR_AND_DAY, who, what)
        return found.new, found.seen, found.wait

    assert see(first, "a", "b") == (2, (2, 2), None)
    clock.advance(timedelta(minutes=10))
    assert see(second, "a", "b", "b") == (0, (2, 2), None)
    for limiter in (first, second, first):
        assert see(limiter, "c", "d") == (2, (4, 4), timedelta(minutes=50))
    assert see(second, "c") == (1, (3, 3), None)
    assert see(first, "d", who="you") == (1, (1, 1), None)

    clock.advance(timedelta(minutes=50))
    assert see(second, "a") == (1, (2, 3), None)
    assert see(first, "d", "e") == (2, (4, 5), timedelta(minutes=10))
    clock.advance(timedelta(minutes=10))
    assert see(first, "d", "e") == (2, (3, 5), None)
    clock.advance(timedelta(hours=2))
    wait = timedelta(days=1) - timedelta(hours=3, minutes=10)
    assert see(second, "f") == (1, (1, 6), wait)
    assert see(second, "f")[2] == wait
    assert see(first, "b") == (1, (1, 5), None)


def test_two_servers_never_let_more_through_at_the_same_moment(two_servers) -> None:
    _, *servers = two_servers

    def see(number):
        what = [f"{number}-{part}" for part in range(2)]
        return servers[number % 2].see([Limit("test.seen", 20, HOUR)], "me", what).wait is None

    with ThreadPoolExecutor(8) as pool:
        first = list(pool.map(see, range(60)))
    assert sum(first) == 10
    assert [see(number) for number in range(60)] == first


def test_more_than_the_limit_at_once_waits_for_all_of_it(two_servers) -> None:
    _, limiter, _ = two_servers
    found = limiter.see(HOUR_AND_DAY, "me", "abcd")
    assert (found.new, found.wait) == (4, timedelta(hours=1))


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


def left_after(limiter) -> list[int]:
    seen = [limiter.left(THREE, "someone")]
    for _ in range(4):
        limiter.wait_for(THREE, "someone")
        seen.append(limiter.left(THREE, "someone"))
    return seen


def test_what_is_left_is_told_without_counting() -> None:
    assert left_after(LocalRateLimiter(FrozenClock())) == [3, 2, 1, 0, 0]


def test_redis_tells_what_is_left_too(redis_server) -> None:
    redis, _, _ = redis_server
    redis.flushall()
    clock = FrozenClock()
    limiter = SharedRateLimiter(redis, clock, KEY)
    assert left_after(limiter) == [3, 2, 1, 0, 0]
    clock.advance(timedelta(minutes=2))
    assert limiter.left(THREE, "someone") == 3


def given_back(limiter) -> list[int]:
    tries(limiter, count=3)
    limiter.give_back(THREE, "someone")
    seen = [limiter.left(THREE, "someone")]
    for _ in range(4):
        limiter.give_back(THREE, "someone")
    return [*seen, limiter.left(THREE, "someone")]


def test_an_attempt_can_be_given_back_and_never_more_than_were_made(redis_server) -> None:
    redis, _, _ = redis_server
    redis.flushall()
    assert given_back(LocalRateLimiter(FrozenClock())) == [1, 3]
    assert given_back(SharedRateLimiter(redis, FrozenClock(), KEY)) == [1, 3]
