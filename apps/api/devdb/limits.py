from collections.abc import Collection, Sequence
from datetime import timedelta

from app.shared.limits import Limit, Sight


class NoLimits:
    def wait_for(self, limit: Limit, who: str) -> timedelta | None:
        return None

    def wait_left(self, limit: Limit, who: str) -> timedelta | None:
        return None

    def left(self, limit: Limit, who: str) -> int:
        return limit.count

    def give_back(self, limit: Limit, who: str) -> None:
        return None

    def see(self, limits: Sequence[Limit], who: str, what: Collection[str]) -> Sight:
        return Sight(0, (0,) * len(limits), None)
