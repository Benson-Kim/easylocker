import threading
from datetime import datetime


class RetryBudget:
    """A token bucket shared by the threads of one lane. First attempts are free and go
    first, so a failing provider cannot starve new work."""

    def __init__(self, per_minute: int = 60) -> None:
        self._capacity = float(per_minute)
        self._tokens = self._capacity
        self._refilled_at: datetime | None = None
        self._lock = threading.Lock()

    def allows_retry(self, now: datetime) -> bool:
        with self._lock:
            if self._refilled_at is not None:
                elapsed = max(0.0, (now - self._refilled_at).total_seconds())
                self._tokens = min(self._capacity, self._tokens + elapsed * self._capacity / 60)
            self._refilled_at = now
            return self._tokens >= 1

    def spend(self) -> None:
        with self._lock:
            self._tokens -= 1
