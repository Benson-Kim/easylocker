from datetime import timedelta

from app.shared.limits import Limit


class NoLimits:
    def wait_for(self, limit: Limit, who: str) -> timedelta | None:
        return None

    def wait_left(self, limit: Limit, who: str) -> timedelta | None:
        return None

    def left(self, limit: Limit, who: str) -> int:
        return limit.count

    def give_back(self, limit: Limit, who: str) -> None:
        return None
