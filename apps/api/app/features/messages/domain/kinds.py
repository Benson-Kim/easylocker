from collections.abc import Mapping
from dataclasses import dataclass
from datetime import timedelta
from enum import Enum
from types import MappingProxyType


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
    TAKEN_BY_ANOTHER = "taken_by_another"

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
    HOLD_OVERDUE = "hold_overdue"
    MADE_ANSWERABLE = "made_answerable"
    SELLER_TERMS = "seller_terms"
    GRAVE_CLAIM = "grave_claim"
    CLAIMS_WAIT = "claims_wait"
    CLAIM_ANSWERED = "claim_answered"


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
        Kind.TAKEN_BY_ANOTHER,
        Kind.REFUSED,
        Kind.REFUSED_BY_BUYER,
        Kind.TERMS_WILL_CHANGE,
        Kind.SELLER_TERMS,
        Kind.CLAIMS_WAIT,
        Kind.CLAIM_ANSWERED,
    }
)
"""Nobody stands at a counter for these, so they do not wake anybody."""
CAN_BE_STOPPED = frozenset({Kind.COMING, Kind.LAST_DAY, Kind.LATE})
"""A person can do without these and still get the parcel."""
NOT_DURING_A_HOLD = CODES - {Kind.PHONE_CHECK, Kind.SIGN_IN_CODE} | frozenset(
    {
        Kind.COMING,
        Kind.PAY_SELLER,
        Kind.LAST_DAY,
        Kind.MORE_TIME,
        Kind.LATE,
        Kind.LATE_TO_BUYERS,
        Kind.GOING_BACK,
        Kind.PLACE_BACK,
    }
)
"""They say that a parcel moves or that somebody can come for it. While people stopped it that is
not true, so each of them asks for the hold in the moment it is sent."""
_ABOUT_MONEY = "it is about money between seller and buyer, which a hold does not stop"
_WHAT_HAPPENED = "it says what somebody did, and whom it is about has to hear that at once"
_NO_PARCEL = "it is not about one parcel that waits or moves"
MAY_GO_OUT_DURING_A_HOLD: Mapping[Kind, str] = MappingProxyType(
    {
        Kind.FEE_RETURNED: _ABOUT_MONEY,
        Kind.PAYMENT_WAITS: _ABOUT_MONEY,
        Kind.PAYMENT_WAIT_ENDED: _ABOUT_MONEY,
        Kind.PAYMENT_CAME: _ABOUT_MONEY,
        Kind.PAYMENT_NOT_FOUND: _ABOUT_MONEY,
        Kind.PAYMENT_WAIVED: _ABOUT_MONEY,
        Kind.MONEY_TO_COME_BACK: _ABOUT_MONEY,
        Kind.MONEY_SAID_REPAID: _ABOUT_MONEY,
        Kind.PAYMENT_ASKED: _ABOUT_MONEY,
        Kind.PAYMENT_REMINDER: _ABOUT_MONEY,
        Kind.MONEY_TO_PAY_BACK: _ABOUT_MONEY,
        Kind.REFUSED: _WHAT_HAPPENED,
        Kind.REFUSED_BY_BUYER: _WHAT_HAPPENED,
        Kind.PUT_BACK: _WHAT_HAPPENED,
        Kind.TAKEN_BY_ANOTHER: _WHAT_HAPPENED,
        Kind.OTHER_COLLECTOR: _WHAT_HAPPENED,
        Kind.CODE_LOCKED: _WHAT_HAPPENED,
        Kind.PLACE_OUT: "it is how the recipient hears that they cannot come, also for a hold",
        Kind.NOT_SENT: "it takes back what was said, and asks nobody to come",
        Kind.SEALED: "it says how the goods are packed, and asks nobody to come",
        Kind.DO_NOT_SEND: "it stops a parcel that is still with its seller",
        Kind.PLACE_LOST: "the seller has to choose another place, whenever it goes on",
        Kind.PHONE_CHECK: _NO_PARCEL,
        Kind.SIGN_IN_CODE: _NO_PARCEL,
        Kind.PASSWORD_CHANGED: _NO_PARCEL,
        Kind.EMAIL_NOT_ACCEPTED: _NO_PARCEL,
        Kind.TILL_CHANGED: _NO_PARCEL,
        Kind.PHONE_ON_HOLD: _NO_PARCEL,
        Kind.TERMS_WILL_CHANGE: _NO_PARCEL,
        Kind.EMERGENCY_ADMIN: _NO_PARCEL,
        Kind.MANY_PARCELS: _NO_PARCEL,
        Kind.NEW_APPROVER: _NO_PARCEL,
        Kind.WAY_IN_SEARCHED: _NO_PARCEL,
        Kind.MANY_PHONE_CHECKS: _NO_PARCEL,
        Kind.SELLER_TERMS: _NO_PARCEL,
        Kind.HOLD_OVERDUE: "it asks our own people to look at the hold",
        Kind.MADE_ANSWERABLE: _WHAT_HAPPENED,
        Kind.GRAVE_CLAIM: "it asks our own people to decide a claim",
        Kind.CLAIMS_WAIT: "it asks our own people to decide a claim",
        Kind.CLAIM_ANSWERED: _WHAT_HAPPENED,
    }
)
"""Each with the reason why it is true and harmless while a parcel stands still."""
FOR_THE_RECIPIENT = frozenset(list(Kind)[: list(Kind).index(Kind.CODE_FOR_PICK_UP)])


@dataclass(frozen=True)
class Patience:
    """How long a report may take before the next provider sends the message."""

    for_codes: timedelta
    for_others: timedelta

    def with_kind(self, kind: Kind) -> timedelta:
        return self.for_codes if kind in CODES else self.for_others
