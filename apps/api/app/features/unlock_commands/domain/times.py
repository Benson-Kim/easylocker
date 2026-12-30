from datetime import datetime, timedelta

from app.features.unlock_commands.domain.errors import InvalidUnlockCommandError


def require_aware(moment: datetime) -> None:
    if moment.utcoffset() is None:
        raise InvalidUnlockCommandError("a time has no time zone")


def require_positive(duration: timedelta) -> None:
    if duration <= timedelta(0):
        raise InvalidUnlockCommandError("a duration must be longer than zero")
