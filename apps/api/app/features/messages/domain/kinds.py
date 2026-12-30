from dataclasses import dataclass
from datetime import timedelta
from enum import Enum


class Language(str, Enum):
    ENGLISH = "en"
    SWAHILI = "sw"


class Kind(str, Enum):
    COMING = "coming"
    CODE_AT_SHOP = "code_at_shop"
    CODE_FOR_DOOR = "code_for_door"
    CODE_REPLACED = "code_replaced"
    PAY_SELLER = "pay_seller"
    LAST_DAY = "last_day"
    LATE = "late"
    GOING_BACK = "going_back"
    FEE_RETURNED = "fee_returned"
    CODE_LOCKED = "code_locked"
    PAYMENT_WAITS = "payment_waits"
    PAYMENT_WAIT_ENDED = "payment_wait_ended"
    PAYMENT_CAME = "payment_came"
    PAYMENT_NOT_FOUND = "payment_not_found"
    PAYMENT_WAIVED = "payment_waived"
    MONEY_TO_COME_BACK = "money_to_come_back"
    MONEY_SAID_REPAID = "money_said_repaid"
    SEALED = "sealed"
    REFUSED = "refused"
    PUT_BACK = "put_back"
    PLACE_OUT = "place_out"
    PLACE_BACK = "place_back"
    PHONE_CHECK = "phone_check"
    MORE_TIME = "more_time"
    NOT_SENT = "not_sent"
    OTHER_COLLECTOR = "other_collector"
    NUMBER_WILL_CHANGE = "number_will_change"
    WE_WROTE_YOU_HAVE_IT = "we_wrote_you_have_it"
    WHAT_WE_FOUND = "what_we_found"

    CODE_FOR_PICK_UP = "code_for_pick_up"
    CODE_FOR_RETURN = "code_for_return"
    CODE_FOR_HAND_ON = "code_for_hand_on"
    LATE_TO_BUYERS = "late_to_buyers"
    PAYMENT_ASKED = "payment_asked"
    PAYMENT_REMINDER = "payment_reminder"
    MONEY_TO_PAY_BACK = "money_to_pay_back"
    PLACE_LOST = "place_lost"
    REFUSED_BY_BUYER = "refused_by_buyer"
    DO_NOT_SEND = "do_not_send"
    ASK_ABOUT_NUMBER = "ask_about_number"
    BUYERS_NUMBER_CHANGES = "buyers_number_changes"

    SIGN_IN_CODE = "sign_in_code"
    PASSWORD_CHANGED = "password_changed"  # noqa: S105
    EMAIL_NOT_ACCEPTED = "email_not_accepted"
    TILL_CHANGED = "till_changed"
    PHONE_ON_HOLD = "phone_on_hold"
    TERMS_WILL_CHANGE = "terms_will_change"
    EMERGENCY_ADMIN = "emergency_admin"
    MANY_PARCELS = "many_parcels"
    NEW_APPROVER = "new_approver"
    WAY_IN_SEARCHED = "way_in_searched"
    MANY_PHONE_CHECKS = "many_phone_checks"
    MADE_ANSWERABLE = "made_answerable"
    WHAT_WE_FOUND_FOR_YOU = "what_we_found_for_you"


class Wish(str, Enum):
    """What somebody asked for on the page of a parcel that only its recipient may decide."""

    OTHER_COLLECTOR = "other_collector"
    OTHER_PLACE = "other_place"
    REFUSE = "refuse"
    SEE = "see"


COLLECTION_CODES = frozenset({Kind.CODE_AT_SHOP, Kind.CODE_FOR_DOOR, Kind.CODE_REPLACED})
"""The recipient gets the parcel with these. The code of a PHONE_CHECK opens nothing."""
CODES = COLLECTION_CODES | frozenset(
    {
        Kind.PHONE_CHECK,
        Kind.CODE_FOR_PICK_UP,
        Kind.CODE_FOR_RETURN,
        Kind.CODE_FOR_HAND_ON,
        Kind.SIGN_IN_CODE,
    }
)
CAN_WAIT = frozenset(
    {
        Kind.COMING,
        Kind.PAY_SELLER,
        Kind.LAST_DAY,
        Kind.LATE,
        Kind.GOING_BACK,
        Kind.FEE_RETURNED,
        Kind.LATE_TO_BUYERS,
        Kind.MONEY_TO_COME_BACK,
        Kind.MONEY_SAID_REPAID,
        Kind.MONEY_TO_PAY_BACK,
        Kind.PLACE_LOST,
        Kind.PLACE_OUT,
        Kind.PLACE_BACK,
        Kind.SEALED,
        Kind.REFUSED_BY_BUYER,
        Kind.TERMS_WILL_CHANGE,
    }
)
"""Nobody stands at a counter for these, so they do not wake anybody."""
NOBODYS_TASK = frozenset({Kind.PHONE_CHECK, Kind.NUMBER_WILL_CHANGE})
"""When it reaches nobody. Whoever asked for a check sits at the page, where a task would come too
late and anybody could make many. A number that changes is often one that nobody has."""
HAS_TO_ARRIVE = frozenset({Kind.WE_WROTE_YOU_HAVE_IT})
"""When nobody knows whether it reached them, somebody calls: they can only deny what they read."""
CAN_BE_STOPPED = frozenset({Kind.COMING, Kind.LAST_DAY, Kind.LATE})
"""A person can do without these and still get the parcel."""
FOR_THE_RECIPIENT = frozenset(list(Kind)[: list(Kind).index(Kind.CODE_FOR_PICK_UP)])


@dataclass(frozen=True)
class Patience:
    """How long a report may take before the next provider sends the message."""

    for_codes: timedelta
    for_others: timedelta

    def with_kind(self, kind: Kind) -> timedelta:
        return self.for_codes if kind in CODES else self.for_others
