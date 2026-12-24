"""What a person is told when a parcel rule says no. Each code is one state of a screen."""

from collections.abc import Iterator
from contextlib import contextmanager

from app.features.parcels.domain.errors import (
    IllegalParcelTransitionError,
    InvalidParcelDataError,
    ParcelDoesNotFitError,
    PhoneNotConfirmedError,
    ProhibitedItemsNotAcceptedError,
    QuoteExpiredError,
    RefusedError,
)
from app.features.parcels.domain.money import Money
from app.features.parcels.ports import LocationCard, NewPrice
from app.shared.errors import AppError, Conflict, NotFound, ValidationFailed


def parcel_not_found() -> NotFound:
    return NotFound("Parcel not found.")


def recipient_not_found() -> NotFound:
    return NotFound("Saved recipient not found.")


def seller_not_active(status: str | None) -> Conflict:
    reason = (
        "Your organisation is waiting for approval. You can book once it is approved."
        if status == "pending"
        else "Your organisation cannot book parcels now. Contact support."
    )
    return Conflict(reason, code="seller_not_active", details={"status": status})


def quote_not_found() -> NotFound:
    return NotFound("This quote was not found. Ask for a new price.", code="quote_not_found")


def address_not_found() -> NotFound:
    return NotFound("This address was not found.", code="address_not_found")


def address_without_area() -> Conflict:
    return Conflict(
        "This address has no area, so its price cannot be checked. Enter it again with its area.",
        code="address_without_area",
    )


def no_route() -> Conflict:
    return Conflict(
        "No hub can move a parcel between these two areas yet.",
        code="no_route",
    )


def location_not_found() -> NotFound:
    return NotFound("This pickup place was not found.", code="location_not_found")


def quote_already_booked() -> Conflict:
    return Conflict(
        "A parcel was already booked with this quote. Ask for a new price to book another.",
        code="quote_already_booked",
    )


def _money(money: Money) -> dict[str, str]:
    return {"amount": str(money.amount), "currency": money.currency}


def price_changed(new: NewPrice) -> Conflict:
    return Conflict(
        "The price changed since you saw it. Check the new price and confirm again.",
        code="price_changed",
        details={
            "quote_id": new.quote_id,
            "option_id": new.option_id,
            "before": _money(new.before),
            "after": _money(new.after),
        },
    )


def destination_mismatch() -> ValidationFailed:
    return ValidationFailed(
        "The quote is for another destination. Ask for a new price.", code="destination_mismatch"
    )


def location_unavailable(location: LocationCard) -> Conflict:
    return Conflict(
        "This pickup place takes no new parcels at the moment. Choose another.",
        code="location_unavailable",
        details={"location_id": location.id, "status": location.status},
    )


def no_capacity(location_id: str) -> Conflict:
    return Conflict(
        "This pickup place has no room left for a parcel of this size. Choose another.",
        code="no_capacity",
        details={"location_id": location_id},
    )


def recipient_must_prepay() -> Conflict:
    return Conflict(
        "This recipient must pay before delivery. Book without pay-on-delivery.",
        code="recipient_must_prepay",
    )


def recipient_already_saved() -> Conflict:
    return Conflict(
        "You already have a saved recipient with this phone number.",
        code="recipient_already_saved",
    )


def return_not_possible() -> Conflict:
    return Conflict(
        "A return can be asked for once delivery has failed, was refused, or the pickup time has"
        " passed.",
        code="return_not_possible",
    )


def return_already_planned() -> Conflict:
    return Conflict("This parcel is already on its way back to you.", code="return_already_planned")


def _refusal(error: InvalidParcelDataError | RefusedError) -> AppError:
    match error:
        case PhoneNotConfirmedError():
            return ValidationFailed(
                "The two phone numbers are not the same.", code="phone_not_confirmed"
            )
        case ProhibitedItemsNotAcceptedError():
            return ValidationFailed(
                "Confirm that the parcel holds nothing prohibited.",
                code="prohibited_items_not_accepted",
            )
        case InvalidParcelDataError():
            return ValidationFailed(f"This cannot be accepted: {error}.")
        case QuoteExpiredError():
            return Conflict("This quote has expired. Ask for a new price.", code="quote_expired")
        case ParcelDoesNotFitError():
            return Conflict(
                "The parcel is too big or too heavy for this choice.",
                code="parcel_does_not_fit",
                details={"problems": list(error.problems)},
            )
        case IllegalParcelTransitionError():
            return Conflict(
                "This is not possible in the parcel's current state.",
                code="not_possible_in_this_state",
                details={"status": error.state},
            )
        case _:
            return Conflict("This is not possible right now.", code="refused")


@contextmanager
def telling_the_person() -> Iterator[None]:
    """Business refusals and wrong input become answers. A `SystemFaultError` is ours, so it goes
    on and is logged as a failure."""
    try:
        yield
    except (InvalidParcelDataError, RefusedError) as error:
        raise _refusal(error) from error
