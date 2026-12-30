from collections.abc import Callable
from uuid import UUID

from app.features.buyers.domain.phone_check import AN_HOUR, MOST_IN_AN_HOUR
from app.features.buyers.ports import PhoneChecks, TellsRecipients
from app.shared.request_context import RequestContext


class SendingChecks:
    """Only what is really sent counts for everybody together. Else a stranger could use that up
    with numbers that nobody has."""

    def __init__(
        self,
        context: RequestContext,
        checks: PhoneChecks,
        tells: TellsRecipients,
        tell_staff: Callable[[], None],
    ) -> None:
        self._context = context
        self._checks = checks
        self._tells = tells
        self._tell_staff = tell_staff

    def send(self, check_id: UUID) -> None:
        """A redelivery sends nothing twice. Whether the check still works is asked when the message
        leaves."""
        now, check = self._context.now(), self._checks.with_id(check_id)
        if check is None or check.parcel_id is None or check.sent_at or check.was_held:
            return
        if self._checks.sent_since(now - AN_HOUR) >= MOST_IN_AN_HOUR:
            if not self._checks.any_held_since(now - AN_HOUR):
                self._tell_staff()
            check.was_held = True
        else:
            check.sent_at = now
            self._tells.phone_check(check.parcel_id, check.id, check.wish)
        self._checks.save(check)
