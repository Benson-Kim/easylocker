from collections.abc import Collection
from uuid import UUID

from app.features.payments.domain.money import Money
from app.shared.errors import Conflict, NotFound, ValidationFailed


def nothing_due(parcel_ids: Collection[UUID]) -> Conflict:
    return Conflict(
        "One of these parcels has nothing to pay now. Load the list again.",
        code="nothing_due",
        details={"parcel_ids": sorted(map(str, parcel_ids))},
    )


def total_changed(total: Money) -> Conflict:
    return Conflict(
        "The amount is another one by now. Look at it before you pay.",
        code="total_changed",
        details={"total": str(total.amount), "currency": total.currency},
    )


def not_whole(total: Money) -> Conflict:
    return Conflict(
        "M-Pesa takes whole shillings only. Pay these together with others, or call us.",
        code="not_whole",
        details={"total": str(total.amount), "currency": total.currency},
    )


def too_much_at_once(most: Money) -> Conflict:
    return Conflict(
        "M-Pesa does not take this much at once. Choose fewer parcels.",
        code="too_much_at_once",
        details={"most": str(most.amount), "currency": most.currency},
    )


def one_currency_only() -> Conflict:
    return Conflict("Pay for one currency at a time.", code="one_currency_only")


def payment_underway(bill_id: UUID) -> Conflict:
    """The page then opens that bill instead of asking for a second payment."""
    return Conflict(
        "A payment for this is still underway. Do not pay again until we know how it ended.",
        code="payment_underway",
        details={"bill_id": str(bill_id)},
    )


def already_paid() -> Conflict:
    return Conflict("This is paid already.", code="already_paid")


def bill_closed() -> Conflict:
    return Conflict(
        "This was given up, or a parcel on it has changed. Choose the parcels again.",
        code="bill_closed",
    )


def bill_not_found() -> NotFound:
    return NotFound("This bill was not found.", code="bill_not_found")


def not_found() -> NotFound:
    return NotFound("This was not found.")


def not_listed_yet() -> Conflict:
    return Conflict(
        "M-Pesa's own list does not have this money yet. Until it does, it may not exist.",
        code="not_listed_yet",
    )


def has_an_owner() -> Conflict:
    return Conflict("Somebody settled this already.", code="already_settled")


def another_amount(due: Money) -> Conflict:
    return Conflict(
        "This is not the amount of that bill.",
        code="another_amount",
        details={"due": str(due.amount), "currency": due.currency},
    )


def bill_was_paid() -> Conflict:
    return Conflict("That bill is paid. Give this money back instead.", code="bill_already_paid")


def nothing_to_ask() -> Conflict:
    return Conflict("The provider has answered. Load it again.", code="nothing_to_ask")


def not_a_phone() -> ValidationFailed:
    return ValidationFailed("Give the mobile number that pays.", code="invalid_phone")
