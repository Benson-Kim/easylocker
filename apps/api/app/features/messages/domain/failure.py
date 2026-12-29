from enum import Enum


class Failure(str, Enum):
    """Why a message did not get there, as far as anybody told us."""

    PHONE_OFF = "phone_off"
    WRONG_NUMBER = "wrong_number"
    BLOCKED = "blocked"
    NO_ROUTE = "no_route"
    NOT_SAID = "not_said"
    NO_ANSWER = "no_answer"
    NO_REPORT = "no_report"
    NO_CREDIT = "no_credit"
    NOT_ALLOWED = "not_allowed"
    UNREACHABLE = "unreachable"
    PROVIDER_FAULT = "provider_fault"

    @property
    def is_the_providers(self) -> bool:
        """It says nothing about the phone, and the next message would fail the same way."""
        return self in _THE_PROVIDERS


_THE_PROVIDERS = frozenset(
    {Failure.NO_CREDIT, Failure.NOT_ALLOWED, Failure.UNREACHABLE, Failure.PROVIDER_FAULT}
)


class Unsent(str, Enum):
    """Why nothing was sent, or nothing more."""

    NOT_NEEDED = "not_needed"
    STOPPED = "stopped"
    NOBODY_TO_TELL = "nobody_to_tell"
