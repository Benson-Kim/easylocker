from enum import Enum


class Side(str, Enum):
    """Who says that something is wrong. SYSTEM: nothing was heard of the parcel for too long."""

    SELLER = "seller"
    BUYER = "buyer"
    SYSTEM = "system"


class ClaimKind(str, Enum):
    LOST = "lost"
    DAMAGED = "damaged"
    MISSING_GOODS = "missing_goods"


class ClaimStatus(str, Enum):
    """OPEN waits for papers, READY for somebody who prepares an answer, PREPARED for who decides,
    HALF_DECIDED for the second one. CLOSED: found, or taken back."""

    OPEN = "open"
    READY = "ready"
    PREPARED = "prepared"
    HALF_DECIDED = "half_decided"
    APPROVED = "approved"
    REFUSED = "refused"
    PAID = "paid"
    CLOSED = "closed"


UNDECIDED = (
    ClaimStatus.OPEN,
    ClaimStatus.READY,
    ClaimStatus.PREPARED,
    ClaimStatus.HALF_DECIDED,
)


class NoLimit(str, Enum):
    """Why the most we pay does not count. A person states it, and a second one agrees."""

    THEFT_BY_OUR_SIDE = "theft_by_our_side"
    ON_PURPOSE = "on_purpose"
    GROSS_CARELESSNESS = "gross_carelessness"
    NO_RIGHT_CODE = "no_right_code"


class NotPaid(str, Enum):
    REFUSED_GOODS = "refused_goods"
    FALSE_CONTENTS = "false_contents"
    BADLY_PACKED = "badly_packed"
    NOT_WITH_US = "not_with_us"
    NO_LOSS = "no_loss"
    NOT_SHOWN = "not_shown"


class TermsOf(str, Enum):
    OURS = "ours"
    CARRIER = "carrier"


class Part(str, Enum):
    """What is paid. PRICE is all that the seller paid for the parcel."""

    GOODS = "goods"
    PRICE = "price"


class LookBecause(str, Enum):
    """What somebody has to look at, though the claim itself goes on as it is."""

    PAID_IN_DOUBT = "paid_in_doubt"
    TOLD_AFTER_PAYMENT = "told_after_payment"
    FOUND_AFTER_DECISION = "found_after_decision"


class ClaimStep(str, Enum):
    TOLD = "told"
    PAPERS = "papers"
    PREPARED = "prepared"
    SENT_BACK = "sent_back"
    AGREED = "agreed"
    APPROVED = "approved"
    REFUSED = "refused"
    OBJECTED = "objected"
    CLOSED = "closed"
    PAID = "paid"
    LOOKED = "looked"
