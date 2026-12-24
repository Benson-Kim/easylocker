class AppError(Exception):
    """A refusal the caller can act on. Messages are shown to users, so they carry no secrets."""

    code = "error"
    message = "The request could not be completed."

    def __init__(self, message: str | None = None, *, code: str | None = None) -> None:
        self.message = message or type(self).message
        self.code = code or type(self).code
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


class NotFound(AppError):
    code = "not_found"
    message = "Not found."


class Conflict(AppError):
    code = "conflict"
    message = "This clashes with the current state. Reload and try again."


class StaleVersion(Conflict):
    code = "stale_version"
    message = "Someone else changed this since you opened it. Reload and try again."


class IdempotencyKeyReused(ValidationFailed):
    code = "idempotency_key_reused"
    message = "This idempotency key was already used for a different request."


class Unavailable(AppError):
    code = "unavailable"
    message = "The service is busy. Try again shortly."


class TooLarge(AppError):
    code = "request_too_large"
    message = "The request is too large."
