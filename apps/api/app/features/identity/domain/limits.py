from dataclasses import dataclass
from datetime import timedelta


@dataclass(frozen=True)
class Limit:
    """At most count attempts in any stretch of time as long as per."""

    name: str
    count: int
    per: timedelta

    def when_counting_alone(self) -> "Limit":
        """Each server counts only what it sees while the shared counter is unreachable, so each
        allows half."""
        return Limit(self.name, max(1, self.count // 2), self.per)


SIGN_INS_PER_ADDRESS = Limit("sign_in.address", 60, timedelta(minutes=5))
CODE_REQUESTS_PER_ADDRESS = Limit("code_request.address", 30, timedelta(minutes=10))

PASSWORDS_FROM_ONE_PLACE = (
    Limit("password.place.minute", 5, timedelta(minutes=1)),
    Limit("password.place.quarter", 10, timedelta(minutes=15)),
    Limit("password.place.hour", 15, timedelta(hours=1)),
)
CODES_TRIED_FROM_ONE_PLACE = (
    Limit("code.place.minute", 5, timedelta(minutes=1)),
    Limit("code.place.hour", 10, timedelta(hours=1)),
    Limit("code.place.day", 15, timedelta(days=1)),
)
CODE_REQUESTS_FROM_ONE_PLACE = (
    Limit("code_request.place.pause", 1, timedelta(seconds=30)),
    Limit("code_request.place.minutes", 3, timedelta(minutes=5)),
    Limit("code_request.place.hour", 5, timedelta(hours=1)),
)
"""Counted for one account and one address together. The wait grows with every step."""

PASSWORDS_FROM_NEW_PLACES = Limit("password.new_places", 40, timedelta(hours=1))
CODE_REQUESTS_FROM_NEW_PLACES = Limit("code_request.new_places", 15, timedelta(hours=1))
"""Counted for one account over every address it has not signed in from. No single address can
reach them alone."""

CODE_REQUESTS_WITH_PASSWORD = (
    Limit("code_request.proven.pause", 1, timedelta(seconds=30)),
    Limit("code_request.proven.hour", 5, timedelta(hours=1)),
)
PASSWORD_CHANGES_PER_PERSON = Limit("password_change.person", 10, timedelta(days=1))

INVITATIONS_PER_PERSON = Limit("invitation.person", 50, timedelta(days=1))
INVITATIONS_PER_ORGANISATION = Limit("invitation.organisation", 100, timedelta(days=1))
INVITATIONS_BEFORE_APPROVAL = Limit("invitation.pending_organisation", 10, timedelta(days=1))
REGISTRATIONS_PER_PERSON = Limit("registration.person", 5, timedelta(days=1))
