import threading
from collections import Counter
from collections.abc import Collection, Mapping


class ThreadShare:
    """Shared by the threads of one lane. Stops one slow consumer from holding all of them."""

    def __init__(self, limits: Mapping[str, int] | None = None) -> None:
        self._limits = dict(limits or {})
        self._held: Counter[str] = Counter()
        self._lock = threading.Lock()

    def full(self) -> Collection[str]:
        with self._lock:
            return {name for name, limit in self._limits.items() if self._held[name] >= limit}

    def take(self, consumer: str) -> bool:
        with self._lock:
            limit = self._limits.get(consumer)
            if limit is not None and self._held[consumer] >= limit:
                return False
            self._held[consumer] += 1
            return True

    def give_back(self, consumer: str) -> None:
        with self._lock:
            self._held[consumer] -= 1
