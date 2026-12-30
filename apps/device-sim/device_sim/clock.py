from typing import Protocol

SECOND_MS = 1_000
MINUTE_MS = 60 * SECOND_MS
HOUR_MS = 60 * MINUTE_MS
DAY_MS = 24 * HOUR_MS


class Clock(Protocol):
    def now_ms(self) -> int: ...


class WorldClock:
    """True time in the simulated world. It is also what the server reads."""

    def __init__(self, start_ms: int) -> None:
        self._now_ms = start_ms

    def now_ms(self) -> int:
        return self._now_ms

    def advance(self, by_ms: int) -> None:
        if by_ms < 0:
            raise ValueError("true time never goes back")
        self._now_ms += by_ms

    def advance_to(self, at_ms: int) -> None:
        self.advance(at_ms - self._now_ms)


class DeviceClock:
    """What one device believes the time is."""

    def __init__(self, world: Clock, offset_ms: int = 0) -> None:
        self._world = world
        self._offset_ms = offset_ms

    def now_ms(self) -> int:
        return self._world.now_ms() + self._offset_ms

    def shift(self, by_ms: int) -> None:
        self._offset_ms += by_ms

    def correct(self) -> None:
        self._offset_ms = 0
