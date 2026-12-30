from datetime import timedelta

from app.shared.errors import (
    Conflict,
    Forbidden,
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


def digits_needed() -> Forbidden:
    return Forbidden("Give the last digits of your phone first.", code="digits_needed")


def already_left() -> Conflict:
    return Conflict("The parcel has left its seller already.", code="already_left")


def asked_too_often(wait: timedelta) -> TooManyRequests:
    return TooManyRequests(wait, code="asked_too_often")


def phone_check_needed() -> Forbidden:
    return Forbidden(
        "Type the code we send to the phone of this parcel first.", code="phone_check_needed"
    )


def not_a_name() -> ValidationFailed:
    return ValidationFailed("Write the name as on the ID, first and last.", code="invalid_name")


def nobody_collects_it() -> Conflict:
    return Conflict("This parcel is not waiting for anybody at a shop.", code="not_for_collecting")


def nothing_to_pay() -> Conflict:
    return Conflict("Nothing is paid to the seller for this parcel.", code="nothing_to_pay")


def not_to_be_paid_now() -> Conflict:
    return Conflict(
        "It is paid when the parcel is in front of the recipient.", code="not_to_be_paid_now"
    )


def said_often_enough() -> Conflict:
    return Conflict(
        "It was said as often as we ask the seller. A person helps now.", code="said_often_enough"
    )
