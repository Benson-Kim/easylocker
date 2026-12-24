import hashlib
import hmac
import logging
import threading
from collections import OrderedDict, deque
from datetime import datetime, timedelta
from uuid import uuid4

from redis import Redis
from redis.backoff import NoBackoff
from redis.exceptions import RedisError
from redis.retry import Retry

from app.features.identity.domain.limits import Limit
from app.shared.clock import Clock
from app.shared.logs import log_event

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
        self._guard = threading.Lock()

    def wait_for(self, limit: Limit, who: str) -> timedelta | None:
        now = self._clock.now()
        with self._guard:
            seen = self._attempts.setdefault((limit.name, who), deque())
            self._attempts.move_to_end((limit.name, who))
            while len(self._attempts) > self._most_tracked:
                self._attempts.popitem(last=False)
            while seen and seen[0] <= now - limit.per:
                seen.popleft()
            if len(seen) >= limit.count:
                return seen[0] + limit.per - now
            seen.append(now)
            return None


class SharedRateLimiter:
    """Counts in Redis, for all servers together. While Redis is unreachable it counts here, with
    lower limits, and asks Redis again every few seconds."""

    def __init__(self, redis: Redis, clock: Clock, key: bytes) -> None:
        self._redis = redis
        self._clock = clock
        self._key = key
        self._alone = LocalRateLimiter(clock)
        self._count = redis.register_script(COUNT_ATTEMPT)
        self._redis_rests_until: datetime | None = None

    def wait_for(self, limit: Limit, who: str) -> timedelta | None:
        name = self._name(limit, who)
        now = self._clock.now()
        if self._redis_rests_until is None or now >= self._redis_rests_until:
            try:
                wait = self._ask_redis(limit, name, now)
            except RedisError as error:
                self._redis_rests_until = now + TRY_REDIS_AGAIN_AFTER
                log_event(logger, logging.WARNING, "rate_limit.redis_unreachable", failure=error)
            else:
                if self._redis_rests_until is not None:
                    log_event(logger, logging.INFO, "rate_limit.redis_back")
                    self._redis_rests_until = None
                return wait
        return self._alone.wait_for(limit.when_counting_alone(), name)

    def _ask_redis(self, limit: Limit, name: str, now: datetime) -> timedelta | None:
        moment = int(now.timestamp() * 1000)
        per = int(limit.per / timedelta(milliseconds=1))
        wait = int(self._count(keys=[name], args=[moment, per, limit.count, uuid4().hex]))
        return timedelta(milliseconds=wait) if wait else None

    def _name(self, limit: Limit, who: str) -> str:
        """Phone numbers and email addresses are not readable in Redis."""
        digest = hmac.digest(self._key, f"{limit.name}\0{who}".encode(), hashlib.sha256)
        return f"rate:{limit.name}:{digest.hex()}"
