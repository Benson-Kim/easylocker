from datetime import datetime, timedelta, timezone


class FrozenClock:
    """Stands still until a test moves it."""

    def __init__(self, start: datetime | None = None) -> None:
        self._now = start or datetime(2030, 1, 15, 9, 0, tzinfo=timezone.utc)

    def now(self) -> datetime:
        return self._now

    def advance(self, by: timedelta) -> None:
        self._now += by


def moment(text: str) -> datetime:
    """A time as an answer writes it."""
    return datetime.fromisoformat(text.replace("Z", "+00:00"))
