from collections.abc import Collection, Sequence
from datetime import datetime
from uuid import UUID

from app.features.payments.domain.money import Money
from app.features.payments.domain.portal import PortalProblem
from app.shared.errors import Conflict, Forbidden, NotFound, ValidationFailed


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


def place_or_return_it() -> Conflict:
    return Conflict(
        "This money has no owner. Give it to its bill, or give it back.", code="needs_an_owner"
    )


def somebody_else_looks() -> Forbidden:
    return Forbidden(
        "You wrote this return down. Somebody else has to look at it.", code="same_person"
    )


def nothing_to_give_back() -> Conflict:
    return Conflict("There is no money here to give back.", code="nothing_to_give_back")


def more_than_is_left(left: Money) -> Conflict:
    return Conflict(
        "That is more than what was paid and is still here.",
        code="more_than_is_left",
        details={"left": str(left.amount), "currency": left.currency},
    )


def cancel_it_first() -> Conflict:
    return Conflict(
        "This parcel has not travelled. Cancel it, and its money goes back by itself.",
        code="cancel_it_first",
    )


def receipt_not_known() -> Conflict:
    return Conflict(
        "M-Pesa's receipt of this payment is not known yet. Try again in an hour.",
        code="receipt_not_known",
    )


def somebody_else_agrees() -> Forbidden:
    return Forbidden("A second person has to agree, not the one who asked.", code="same_person")


def second_person_first() -> Conflict:
    return Conflict(
        "A second person has to agree before this money goes back.", code="second_person_first"
    )


def already_settled() -> Conflict:
    return Conflict("Somebody settled this already. Load it again.", code="already_settled")


def provider_returns_it() -> Conflict:
    return Conflict(
        "M-Pesa is returning this. Do not return it a second time.", code="provider_returns_it"
    )


def receipt_of_something_else() -> Conflict:
    return Conflict(
        "This is the receipt of another payment. Give the one that M-Pesa made for the reversal.",
        code="receipt_of_something_else",
    )


def nothing_to_pay() -> Conflict:
    return Conflict(
        "Nothing of this claim is to be paid now. Load it again.", code="nothing_to_pay"
    )


def no_payout_number() -> Conflict:
    return Conflict(
        "The seller has not said to which number we pay. Ask an administrator of theirs to set it.",
        code="no_payout_number",
    )


def payout_number_too_new(usable_from: datetime) -> Conflict:
    return Conflict(
        "The seller's number is new. Nothing is paid on it in its first days.",
        code="payout_number_too_new",
        details={"usable_from": usable_from.isoformat()},
    )


def who_decided_does_not_pay() -> Forbidden:
    return Forbidden("Whoever decided a claim does not pay it.", code="other_person_pays")


def not_a_name() -> ValidationFailed:
    return ValidationFailed(
        "Type the name as M-Pesa shows it, without a phone number.", code="invalid_name"
    )


def portal_file(problem: PortalProblem, rows: Sequence[int]) -> ValidationFailed:
    return ValidationFailed(
        PORTAL_WORDS[problem], code=f"portal_{problem.value}", details={"rows": list(rows)}
    )


def portal_file_differs() -> Conflict:
    return Conflict(
        "This file says something else about a receipt than one that was read before. One of the"
        " two was changed. Export it again from the portal.",
        code="portal_file_differs",
    )


PORTAL_WORDS = {
    PortalProblem.NOT_A_TABLE: "This is not a CSV file. Export the statement as CSV.",
    PortalProblem.TOO_LONG: "This file is too long. Export half of the month at a time.",
    PortalProblem.NO_HEADINGS: "The headings of M-Pesa's statement are not in this file.",
    PortalProblem.OTHER_SHORT_CODE: "This is the statement of another PayBill.",
    PortalProblem.UNREADABLE_ROWS: "Some rows cannot be read. Nothing was taken.",
    PortalProblem.WRONG_MONTH: "Some rows are of another month. Nothing was taken.",
    PortalProblem.ROWS_DISAGREE: "One receipt is there twice and says two things.",
    PortalProblem.EMPTY: "There is no completed row in this file.",
}


def not_a_phone() -> ValidationFailed:
    return ValidationFailed("Give the mobile number that pays.", code="invalid_phone")
