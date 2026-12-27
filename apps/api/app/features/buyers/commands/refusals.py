from datetime import timedelta

from app.shared.errors import (
    NotFound,
    TooManyRequests,
    Unauthenticated,
    ValidationFailed,
)


def no_number() -> ValidationFailed:
    return ValidationFailed("This holds no parcel number.", code="invalid_number")


def too_many_tries(wait: timedelta) -> TooManyRequests:
    return TooManyRequests(wait, code="too_many_tries")


def nothing_open() -> Unauthenticated:
    return Unauthenticated("Open your parcel first.", code="open_your_parcel_first")


def link_not_found() -> NotFound:
    return NotFound("This link does not work.", code="link_not_found")
