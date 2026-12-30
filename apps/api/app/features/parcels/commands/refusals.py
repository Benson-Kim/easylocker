"""What a person is told when a parcel rule says no. Each code is one state of a screen."""

from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from datetime import datetime

from app.features.parcels.domain.errors import (
    ContentsRefusedError,
    IllegalParcelTransitionError,
    InvalidParcelDataError,
    ParcelDoesNotFitError,
    ParcelOnHoldError,
    PhoneNotConfirmedError,
    ProhibitedItemsNotAcceptedError,
    QuoteExpiredError,
    RefusedError,
    RefusedGoodsListChangedError,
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


def terms_missing() -> Conflict:
    return Conflict(
        "We cannot take bookings yet, because our terms are not published.", code="terms_missing"
    )


def terms_not_agreed() -> Conflict:
    return Conflict(
        "Our terms are new to you or have changed. An administrator of your business reads them"
        " and agrees, then you can book.",
        code="terms_not_agreed",
    )


def parcel_on_hold() -> Conflict:
    """The same words to everybody, whatever the reason is."""
    return Conflict(
        "This parcel cannot move for now. We are looking at it and it goes on as soon as we are"
        " done.",
        code="parcel_on_hold",
    )


def seller_not_found() -> NotFound:
    return NotFound("Seller not found.")


def quote_not_found() -> NotFound:
    return NotFound("This quote was not found. Ask for a new price.", code="quote_not_found")


def address_not_found() -> NotFound:
    return NotFound("This address was not found.", code="address_not_found")


def address_without_area() -> Conflict:
    return Conflict(
        "This address has no area, so its price cannot be checked. Enter it again with its area.",
        code="address_without_area",
    )


def collection_address_needed() -> Conflict:
    return Conflict(
        "Say where your parcels are picked up before you book.", code="collection_address_needed"
    )


def pickup_area_mismatch(quoted: str, collected: str) -> Conflict:
    return Conflict(
        "The price is for a pickup in another area than your collection address. Ask for a new"
        " price.",
        code="pickup_area_mismatch",
        details={"quoted_area": quoted, "collection_area": collected},
    )


def daily_parcel_limit(limit: int, booked: int, resets_at: datetime) -> Conflict:
    return Conflict(
        f"You can book {limit} parcels a day for now. Book the rest tomorrow, or ask us to raise"
        " your limit.",
        code="daily_parcel_limit",
        details={"limit": limit, "booked": booked, "resets_at": resets_at.isoformat()},
    )


def declared_value_needed(maximum: Money) -> ValidationFailed:
    return ValidationFailed(
        "Say what the parcel is worth.",
        code="declared_value_needed",
        details={"maximum": _money(maximum)},
    )


def declared_value_too_high(maximum: Money) -> Conflict:
    return Conflict(
        f"You can send parcels worth up to {maximum.currency} {maximum.amount} for now. Ask us to"
        " raise your limit.",
        code="declared_value_too_high",
        details={"maximum": _money(maximum)},
    )


def staffed_point_needed(first_parcels: int, handed_over: int) -> Conflict:
    return Conflict(
        f"Your first {first_parcels} parcels go through a staffed point, where the contents are"
        " seen before sealing. Send it to a point, or choose a point to drop it off at.",
        code="staffed_point_needed",
        details={"first_parcels": first_parcels, "handed_over": handed_over},
    )


def drop_off_not_found() -> NotFound:
    return NotFound("This drop-off point was not found.", code="drop_off_not_found")


def drop_off_unavailable(location: LocationCard) -> Conflict:
    return Conflict(
        "This drop-off point takes no parcels at the moment. Choose another.",
        code="drop_off_unavailable",
        details={"location_id": location.id, "status": location.status},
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


def not_possible_in_this_state(status: str) -> Conflict:
    return Conflict(
        "This is not possible in the parcel's current state.",
        code="not_possible_in_this_state",
        details={"status": status},
    )


def no_place_to_keep() -> Conflict:
    return Conflict("A parcel to a door needs no place.", code="no_place_to_keep")


def no_capacity(location_id: str) -> Conflict:
    return Conflict(
        "This pickup place has no room left for a parcel of this size. Choose another.",
        code="no_capacity",
        details={"location_id": location_id},
    )


def till_needed() -> Conflict:
    return Conflict(
        "Add the till or Pochi number your buyers pay to first, or book without pay on delivery.",
        code="till_needed",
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


def buyer_may_object(until: datetime) -> Conflict:
    """`until` is what the message to the recipient says, or a little later when it came late."""
    return Conflict(
        "The buyer was told that they can say until then that they did not refuse it. After that it"
        " comes back by itself.",
        code="buyer_may_object",
        details={"until": until.isoformat()},
    )


def refusal_in_doubt() -> Conflict:
    return Conflict(
        "We do not know yet whether the buyer refused it. We ask them, and then it comes back or is"
        " delivered.",
        code="refusal_in_doubt",
    )


def return_already_planned() -> Conflict:
    return Conflict("This parcel is already on its way back to you.", code="return_already_planned")


def return_not_priced() -> Conflict:
    return Conflict(
        "Nobody has set a price for this way back. Operations has to do that first.",
        code="return_not_priced",
    )


def staff_reason_needed() -> ValidationFailed:
    return ValidationFailed("Say why you send it back.", code="reason_required")


def answer_awaited() -> Conflict:
    return Conflict(
        "The recipient says that they paid, and the seller is still being asked.",
        code="answer_awaited",
    )


def not_at_a_point() -> Conflict:
    return Conflict(
        "The parcel is not at a place where its recipient can collect it.", code="not_at_a_point"
    )


def answer_payment_first() -> Conflict:
    return Conflict(
        "The recipient says that they paid you. Say first whether the money came.",
        code="answer_payment_first",
    )


def pay_back_first(amount: Money) -> Conflict:
    return Conflict(
        f"The recipient paid you {amount.currency} {amount.amount}. Say that you will send it back"
        " to them.",
        code="pay_back_first",
        details={"owed": _money(amount)},
    )


def rider_not_found() -> NotFound:
    return NotFound("This rider was not found.", code="rider_not_found")


def carrier_not_licensed() -> Conflict:
    return Conflict(
        "This rider works for nobody with a courier licence in force. Choose a rider of a licensed"
        " carrier.",
        code="carrier_not_licensed",
    )


def rider_papers_missing(lacking: Sequence[str]) -> Conflict:
    return Conflict(
        "This rider's papers do not let them carry today. Choose somebody else, or put the papers"
        " in order.",
        code="rider_papers_missing",
        details={"missing": list(lacking)},
    )


def rider_has_no_phone() -> Conflict:
    return Conflict(
        "This rider has no phone that can show codes now, so nobody could give them the parcel."
        " Send somebody else.",
        code="rider_has_no_phone",
    )


def no_leg_to_give() -> Conflict:
    return Conflict("No part of this parcel's way is waiting for a rider.", code="no_leg_to_give")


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
        case ContentsRefusedError():
            return Conflict(
                "We do not carry these goods.",
                code="contents_refused",
                details={"categories": list(error.categories)},
            )
        case RefusedGoodsListChangedError():
            return Conflict(
                "The list of goods we do not carry has changed. Read it and answer again.",
                code="refused_goods_list_changed",
                details={"list_version": error.current},
            )
        case ParcelDoesNotFitError():
            return Conflict(
                "The parcel is too big or too heavy for this choice.",
                code="parcel_does_not_fit",
                details={"problems": list(error.problems)},
            )
        case ParcelOnHoldError():
            return parcel_on_hold()
        case IllegalParcelTransitionError():
            return not_possible_in_this_state(error.state)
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


def goes_back_already() -> Conflict:
    return Conflict("The time to collect it is over, and it goes back.", code="goes_back")


def not_waiting_for_collection() -> Conflict:
    return Conflict("It does not wait at a shop or in a locker now.", code="not_waiting")


def recipient_refused_it() -> Conflict:
    return Conflict("Its recipient said that they do not want it.", code="refused")


def whereabouts_in_doubt() -> Conflict:
    return Conflict("Somebody is finding out where this parcel is.", code="in_doubt")


def time_stands_still() -> Conflict:
    return Conflict("The time stands still, so no day is lost now.", code="time_stands_still")


def place_is_closing() -> Conflict:
    return Conflict("The place cannot keep parcels any longer.", code="place_is_closing")


def no_more_time_left() -> Conflict:
    return Conflict("More time was given as often as we can.", code="no_more_time")


def place_needs_the_room() -> Conflict:
    return Conflict("The place is full and needs the room.", code="place_is_full")
