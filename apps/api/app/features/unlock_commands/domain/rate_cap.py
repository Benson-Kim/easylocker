from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from uuid import UUID

from app.features.unlock_commands.domain.errors import InvalidUnlockCommandError
from app.features.unlock_commands.domain.times import require_aware, require_positive


@dataclass(frozen=True)
class RateCap:
    max_commands: int
    window: timedelta

    def __post_init__(self) -> None:
        require_positive(self.window)
        if type(self.max_commands) is not int or self.max_commands < 1:
            raise InvalidUnlockCommandError("a rate cap allows at least one command")


@dataclass(frozen=True)
class PastCommand:
    device_id: UUID
    requested_at: datetime


@dataclass(frozen=True)
class RateDecision:
    """A refusal raises an alarm for a person, because an honest locker stays far below the cap."""

    allowed: bool
    retry_at: datetime | None = None

    @property
    def raises_alarm(self) -> bool:
        return not self.allowed


def decide_open(
    device_id: UUID, past: Sequence[PastCommand], cap: RateCap, now: datetime
) -> RateDecision:
    """Count and insert under one lock on the device, or two requests can share the last place."""
    require_aware(now)
    counted = sorted(
        command.requested_at
        for command in past
        if command.device_id == device_id and command.requested_at > now - cap.window
    )
    if len(counted) < cap.max_commands:
        return RateDecision(allowed=True)
    return RateDecision(allowed=False, retry_at=counted[-cap.max_commands] + cap.window)
