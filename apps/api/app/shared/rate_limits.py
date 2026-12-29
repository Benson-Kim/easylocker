import hashlib
import hmac
import logging
import threading
from collections import OrderedDict, deque
from collections.abc import Callable, Collection, Sequence
from datetime import datetime, timedelta
from typing import TypeVar
from uuid import uuid4

from redis import Redis
from redis.backoff import NoBackoff
from redis.commands.core import Script
from redis.exceptions import RedisError
from redis.retry import Retry

from app.shared.clock import Clock
from app.shared.limits import Limit, Sight
from app.shared.logs import log_event
from app.shared.settings import SharedCounterSettings

Answer = TypeVar("Answer")

logger = logging.getLogger(__name__)

REDIS_TIMEOUT_SECONDS = 0.25
TRY_REDIS_AGAIN_AFTER = timedelta(seconds=5)
MAX_TRACKED = 50_000

# One step in Redis, so that attempts arriving together at several servers cannot all pass.
COUNT_ATTEMPT = """
local now, per, count = tonumber(ARGV[1]), tonumber(ARGV[2]), tonumber(ARGV[3])
redis.call('ZREMRANGEBYSCORE', KEYS[1], '-inf', now - per)
if redis.call('ZCARD', KEYS[1]) < count then
  redis.call('ZADD', KEYS[1], now, ARGV[4])
  redis.call('PEXPIRE', KEYS[1], per)
  return 0
end
local oldest = redis.call('ZRANGE', KEYS[1], 0, 0, 'WITHSCORES')
return math.max(1, tonumber(oldest[2]) + per - now)
"""

READ_ATTEMPTS = """
local now, per, count = tonumber(ARGV[1]), tonumber(ARGV[2]), tonumber(ARGV[3])
redis.call('ZREMRANGEBYSCORE', KEYS[1], '-inf', now - per)
if redis.call('ZCARD', KEYS[1]) < count then return 0 end
local oldest = redis.call('ZRANGE', KEYS[1], 0, 0, 'WITHSCORES')
return math.max(1, tonumber(oldest[2]) + per - now)
"""

COUNT_RECENT = """
redis.call('ZREMRANGEBYSCORE', KEYS[1], '-inf', tonumber(ARGV[1]) - tonumber(ARGV[2]))
return redis.call('ZCARD', KEYS[1])
"""

FORGET_NEWEST = "return #redis.call('ZPOPMAX', KEYS[1])"

# KEYS[1] has the things one person saw, by when. A thing that is refused is not written down.
SEE_THINGS = """
local now, times = tonumber(ARGV[1]), tonumber(ARGV[2])
local first = 3 + 2 * times
local longest = tonumber(ARGV[first - 2])
redis.call('ZREMRANGEBYSCORE', KEYS[1], '-inf', now - longest)
local scores = {}
for i = first, #ARGV do scores[i] = tonumber(redis.call('ZSCORE', KEYS[1], ARGV[i]) or '-1') end
local answer, wait = {0, 0}, 0
for t = 1, times do
  local per, count = tonumber(ARGV[1 + 2 * t]), tonumber(ARGV[2 + 2 * t])
  local new = 0
  for i = first, #ARGV do if scores[i] <= now - per then new = new + 1 end end
  local seen = redis.call('ZCOUNT', KEYS[1], '(' .. (now - per), '+inf') + new
  if t == 1 then answer[2] = new end
  answer[2 + t] = seen
  if new > 0 and seen > count then
    local frees = redis.call('ZRANGEBYSCORE', KEYS[1], '(' .. (now - per), '+inf', 'WITHSCORES',
      'LIMIT', seen - count - 1, 1)
    local at = frees[2] and tonumber(frees[2]) or now
    wait = math.max(wait, 1, at + per - now)
  end
end
answer[1] = wait
if wait == 0 and answer[2] > 0 then
  local shortest = tonumber(ARGV[3])
  for i = first, #ARGV do
    if scores[i] <= now - shortest then redis.call('ZADD', KEYS[1], now, ARGV[i]) end
  end
  redis.call('PEXPIRE', KEYS[1], longest)
end
return answer
"""


def connect(url: str) -> Redis:
    """Opens nothing yet. A slow Redis costs a request at most one short wait."""
    return Redis.from_url(
        url,
        socket_timeout=REDIS_TIMEOUT_SECONDS,
        socket_connect_timeout=REDIS_TIMEOUT_SECONDS,
        retry=Retry(NoBackoff(), 0),
    )


class LocalRateLimiter:
    """Counts in this process only. The least recently seen are forgotten when it is full."""

    def __init__(self, clock: Clock, most_tracked: int = MAX_TRACKED) -> None:
        self._clock = clock
        self._most_tracked = most_tracked
        self._attempts: OrderedDict[tuple[str, str], deque[datetime]] = OrderedDict()
        self._things: OrderedDict[tuple[str, str], dict[str, datetime]] = OrderedDict()
        self._guard = threading.Lock()

    def wait_for(self, limit: Limit, who: str) -> timedelta | None:
        now = self._clock.now()
        with self._guard:
            seen = self._recent(limit, who, now)
            wait = _until_free(seen, limit, now)
            if wait is None:
                seen.append(now)
            return wait

    def wait_left(self, limit: Limit, who: str) -> timedelta | None:
        now = self._clock.now()
        with self._guard:
            return _until_free(self._recent(limit, who, now), limit, now)

    def left(self, limit: Limit, who: str) -> int:
        now = self._clock.now()
        with self._guard:
            return max(0, limit.count - len(self._recent(limit, who, now)))

    def give_back(self, limit: Limit, who: str) -> None:
        now = self._clock.now()
        with self._guard:
            seen = self._recent(limit, who, now)
            if seen:
                seen.pop()

    def see(self, limits: Sequence[Limit], who: str, what: Collection[str]) -> Sight:
        now, things = self._clock.now(), set(what)
        with self._guard:
            key = (limits[0].name, who)
            seen = self._things.setdefault(key, {})
            self._things.move_to_end(key)
            while len(self._things) > self._most_tracked:
                self._things.popitem(last=False)
            for old in [one for one, at in seen.items() if at <= now - limits[-1].per]:
                del seen[old]
            found = [_look(seen, things, limit, now) for limit in limits]
            new = found[0].new
            waits = [one.wait for one in found if one.wait is not None]
            if not waits and new:
                due = [one for one in things if one not in seen or seen[one] <= now - limits[0].per]
                seen.update(dict.fromkeys(due, now))
            return Sight(new, tuple(one.seen[0] for one in found), max(waits, default=None))

    def _recent(self, limit: Limit, who: str, now: datetime) -> deque[datetime]:
        seen = self._attempts.setdefault((limit.name, who), deque())
        self._attempts.move_to_end((limit.name, who))
        while len(self._attempts) > self._most_tracked:
            self._attempts.popitem(last=False)
        while seen and seen[0] <= now - limit.per:
            seen.popleft()
        return seen


def _until_free(seen: deque[datetime], limit: Limit, now: datetime) -> timedelta | None:
    return seen[0] + limit.per - now if len(seen) >= limit.count else None


def _as_wait(milliseconds: int) -> timedelta | None:
    return timedelta(milliseconds=milliseconds) if milliseconds else None


def _look(seen: dict[str, datetime], things: set[str], limit: Limit, now: datetime) -> Sight:
    recent = {one: at for one, at in seen.items() if at > now - limit.per}
    new = len(things - recent.keys())
    count = len(recent) + new
    wait = None
    if new and count > limit.count:
        free_at = sorted(recent.values())[count - limit.count - 1 :]
        wait = (free_at[0] if free_at else now) + limit.per - now
    return Sight(new, (count,), wait)


class SharedRateLimiter:
    """Counts in Redis, for all servers together. While Redis is unreachable it counts here, with
    lower limits, and asks Redis again every few seconds."""

    def __init__(self, redis: Redis, clock: Clock, key: bytes) -> None:
        self._redis = redis
        self._clock = clock
        self._key = key
        self._alone = LocalRateLimiter(clock)
        self._count = redis.register_script(COUNT_ATTEMPT)
        self._look = redis.register_script(READ_ATTEMPTS)
        self._recent = redis.register_script(COUNT_RECENT)
        self._forget = redis.register_script(FORGET_NEWEST)
        self._see = redis.register_script(SEE_THINGS)
        self._redis_rests_until: datetime | None = None

    def wait_for(self, limit: Limit, who: str) -> timedelta | None:
        return self._answer(limit, who, self._count, _as_wait, self._alone.wait_for)

    def wait_left(self, limit: Limit, who: str) -> timedelta | None:
        return self._answer(limit, who, self._look, _as_wait, self._alone.wait_left)

    def left(self, limit: Limit, who: str) -> int:
        return self._answer(
            limit, who, self._recent, lambda seen: max(0, limit.count - seen), self._alone.left
        )

    def give_back(self, limit: Limit, who: str) -> None:
        self._answer(limit, who, self._forget, lambda _: None, self._alone.give_back)

    def see(self, limits: Sequence[Limit], who: str, what: Collection[str]) -> Sight:
        name = self._name(limits[0], who)
        things = sorted({self._digest(one) for one in what})

        def ask(now: datetime) -> Sight:
            times = [int(part) for limit in limits for part in (_ms(limit.per), limit.count)]
            sent: list[int | str] = [_moment(now), len(limits), *times, *things]
            wait, new, *seen = (int(one) for one in self._see(keys=[name], args=sent))
            return Sight(new, tuple(seen), timedelta(milliseconds=wait) if wait else None)

        halves = [limit.when_counting_alone() for limit in limits]
        return self._ask(ask, lambda: self._alone.see(halves, name, things))

    def _answer(
        self,
        limit: Limit,
        who: str,
        shared: Script,
        read: Callable[[int], Answer],
        alone: Callable[[Limit, str], Answer],
    ) -> Answer:
        name = self._name(limit, who)
        return self._ask(
            lambda now: read(self._ask_redis(shared, limit, name, now)),
            lambda: alone(limit.when_counting_alone(), name),
        )

    def _ask(self, shared: Callable[[datetime], Answer], alone: Callable[[], Answer]) -> Answer:
        now = self._clock.now()
        if self._redis_rests_until is None or now >= self._redis_rests_until:
            try:
                answer = shared(now)
            except RedisError as error:
                self._redis_rests_until = now + TRY_REDIS_AGAIN_AFTER
                log_event(logger, logging.WARNING, "rate_limit.redis_unreachable", failure=error)
            else:
                if self._redis_rests_until is not None:
                    log_event(logger, logging.INFO, "rate_limit.redis_back")
                    self._redis_rests_until = None
                return answer
        return alone()

    def _ask_redis(self, script: Script, limit: Limit, name: str, now: datetime) -> int:
        sent: list[int | str] = [_moment(now), _ms(limit.per), limit.count, uuid4().hex]
        return int(script(keys=[name], args=sent))

    def _name(self, limit: Limit, who: str) -> str:
        """Phone numbers and email addresses are not readable in Redis."""
        return f"rate:{limit.name}:{self._digest(f'{limit.name}{chr(0)}{who}')}"

    def _digest(self, text: str) -> str:
        return hmac.digest(self._key, text.encode(), hashlib.sha256).hex()


def _moment(at: datetime) -> int:
    return int(at.timestamp() * 1000)


def _ms(time: timedelta) -> int:
    return int(time / timedelta(milliseconds=1))


def build_rate_limiter(settings: SharedCounterSettings, clock: Clock) -> SharedRateLimiter:
    ring = settings.login_code_key_ring
    return SharedRateLimiter(connect(str(settings.redis_url)), clock, ring.keys[ring.current])
