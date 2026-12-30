from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from uuid import UUID

from app.features.unlock_commands.domain.errors import (
    CommandUnresolvedError,
    IdempotencyKeyReusedError,
)
from app.features.unlock_commands.domain.events import RateCapReached
from app.features.unlock_commands.domain.rate_cap import PastCommand, RateCap, decide_open
from app.features.unlock_commands.domain.times import require_positive
from app.features.unlock_commands.domain.unlock_command import UnlockCommand, UnlockOrder


@dataclass(frozen=True)
class Opening:
    command: UnlockCommand
    is_new: bool


@dataclass(frozen=True)
class OpeningRefused:
    """Returned, not raised, so that the alarm is committed."""

    retry_at: datetime | None
    events: tuple[RateCapReached, ...]


def request_open(
    command_id: UUID,
    order: UnlockOrder,
    nonce: bytes,
    lifetime: timedelta,
    now: datetime,
    *,
    earlier: Sequence[UnlockCommand],
    recent: Sequence[PastCommand],
    cap: RateCap,
) -> Opening | OpeningRefused:
    """The only way to create a command.

    `earlier` is every unresolved command for the compartment plus any holding this key. `recent`
    is every command to the device inside the cap's window. Read both under one lock on the device.
    """
    require_positive(lifetime)
    for command in earlier:
        if command.order.idempotency_key == order.idempotency_key:
            if command.order != order:
                raise IdempotencyKeyReusedError("this key was used for a different command")
            return Opening(command, is_new=False)
    if any(
        command.is_unresolved and command.order.compartment_id == order.compartment_id
        for command in earlier
    ):
        raise CommandUnresolvedError("an earlier command for this door is not settled yet")
    decision = decide_open(order.device_id, recent, cap, now)
    if not decision.allowed:
        return OpeningRefused(decision.retry_at, (RateCapReached(order.device_id),))
    return Opening(UnlockCommand(command_id, order, nonce, now, now + lifetime), is_new=True)
