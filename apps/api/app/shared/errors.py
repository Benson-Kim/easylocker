from collections.abc import Mapping
from datetime import timedelta
from typing import Any

from app.shared.access import Giver


class AppError(Exception):
    """A refusal the caller can act on. Messages are shown to users, so they carry no secrets.

    details holds what a screen needs besides the message, such as an old and a new price. The
    route documents its shape. It is sent only when the error is raised, not with Refused.
    """

    code = "error"
    message = "The request could not be completed."
    retry_after: timedelta | None = None

    def __init__(
        self,
        message: str | None = None,
        *,
        code: str | None = None,
        details: Mapping[str, Any] | None = None,
    ) -> None:
        self.message = message or type(self).message
        self.code = code or type(self).code
        self.details = details
        super().__init__(self.message)


class ValidationFailed(AppError):
    code = "validation_failed"
    message = "Some of the information sent is not valid."


class Unauthenticated(AppError):
    code = "unauthenticated"
    message = "Sign in to continue."


class Forbidden(AppError):
    code = "forbidden"
    message = "You are not allowed to do this."


class MissingPermission(Forbidden):
    """Says which role can give access. It never names a person or the permission's holders."""

    code = "missing_permission"

    def __init__(self, giver: Giver | None) -> None:
        advice = f"{giver.title} can give you access." if giver else "Choose an organisation first."
        super().__init__(f"You do not have access to this. {advice}")
        self.giver = giver


class NotFound(AppError):
    code = "not_found"
    message = "Not found."


class Conflict(AppError):
    code = "conflict"
    message = "This clashes with the current state. Reload and try again."


class StaleVersion(Conflict):
    code = "stale_version"
    message = "Someone else changed this since you opened it. Reload and try again."


class AskerLeft(Conflict):
    """For the second of two people, when the first may not ask for this any more."""

    code = "asker_left"
    message = "Whoever asked for this may not any more. Decline it and ask again."


class IdempotencyKeyReused(ValidationFailed):
    code = "idempotency_key_reused"
    message = "This idempotency key was already used for a different request."


class Unavailable(AppError):
    code = "unavailable"
    message = "The service is busy. Try again shortly."
    retry_after = timedelta(seconds=2)


class TooManyRequests(AppError):
    code = "too_many_requests"
    message = "Too many attempts. Wait before trying again."

    def __init__(
        self, retry_after: timedelta, message: str | None = None, *, code: str | None = None
    ) -> None:
        super().__init__(message, code=code)
        self.retry_after = retry_after


class TooLarge(AppError):
    code = "request_too_large"
    message = "The request is too large."
