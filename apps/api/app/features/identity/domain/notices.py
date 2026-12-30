from enum import Enum


class Notice(str, Enum):
    """A message to someone's own phone, for an outcome the answer itself must not give away, or
    for a change that they have to hear of when someone else made it."""

    PASSWORD_CHANGED = "password_changed"  # noqa: S105
    EMAIL_NOT_ACCEPTED = "email_not_accepted"
    TILL_CHANGED = "till_changed"
    PHONE_ON_HOLD = "phone_on_hold"
    TERMS_WILL_CHANGE = "terms_will_change"
    EMERGENCY_ADMIN = "emergency_admin"
    MANY_PARCELS = "many_parcels"
    NEW_APPROVER = "new_approver"
    HOLD_OVERDUE = "hold_overdue"
    MADE_ANSWERABLE = "made_answerable"
    SELLER_TERMS = "seller_terms"
    GRAVE_CLAIM = "grave_claim"
    CLAIMS_WAIT = "claims_wait"
    CLAIM_ANSWERED = "claim_answered"
    WAY_IN_SEARCHED = "way_in_searched"
    MANY_PHONE_CHECKS = "many_phone_checks"
