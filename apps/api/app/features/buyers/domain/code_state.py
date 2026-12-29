"""What somebody hears who asks for their code again. The code itself is never part of it."""

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Literal

SENT_JUST_NOW = timedelta(minutes=2)
"""An SMS can take that long. Whoever presses again before that is not sent a second one."""
SHOWN_AS_SENT = timedelta(minutes=30)

Arrival = Literal["arrived", "failed", "not_said"]


@dataclass(frozen=True)
class Code:
    status: Literal["works", "locked", "over", "to_come", "none"]
    was_told: bool
    is_another: bool
    is_for_a_place: bool


@dataclass(frozen=True)
class LastMessage:
    sent_at: datetime | None
    arrival: Arrival


@dataclass(frozen=True)
class UsedUp:
    times: int
    per: timedelta
    wait: timedelta


@dataclass(frozen=True)
class CodeState:
    kind: Literal["ready", "sent", "too_often", "locked", "not_yet", "cannot_send", "not_needed"]
    at: datetime | None = None
    arrival: Arrival | None = None
    is_another: bool = False
    is_for_a_place: bool = False
    times: int | None = None
    per: Literal["hour", "day"] | None = None


def was_just_sent(asked_at: datetime | None, now: datetime) -> bool:
    return asked_at is not None and now < asked_at + SENT_JUST_NOW


def state_of(
    code: Code,
    asked_at: datetime | None,
    message: LastMessage | None,
    used_up: UsedUp | None,
    out_since: datetime | None,
    now: datetime,
) -> CodeState:
    """`message` is the newest one with a code since they asked. `out_since` is set while no
    provider takes a message."""
    if code.status == "none":
        return CodeState("not_needed")
    if code.status == "locked":
        return CodeState("locked")
    if code.status == "to_come" or not code.was_told:
        return CodeState("not_yet")
    is_news = asked_at is not None and now < asked_at + SHOWN_AS_SENT
    has_left = message is not None and message.sent_at is not None
    if is_news and out_since is not None and not has_left:
        return CodeState("cannot_send", asked_at)
    if used_up is not None and not was_just_sent(asked_at, now):
        per: Literal["hour", "day"] = "hour" if used_up.per <= timedelta(hours=1) else "day"
        return CodeState("too_often", now + used_up.wait, times=used_up.times, per=per)
    if is_news:
        sent_at = message.sent_at if message else None
        arrival = message.arrival if message else "not_said"
        return CodeState("sent", sent_at or asked_at, arrival, code.is_another, code.is_for_a_place)
    return CodeState("ready")
