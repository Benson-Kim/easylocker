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
    MADE_ANSWERABLE = "made_answerable"
    PAYOUT_NUMBER_CHANGED = "payout_number_changed"

    @property
    def text(self) -> str:
        return _TEXTS[self]


_TEXTS = {
    Notice.PAYOUT_NUMBER_CHANGED: (
        "The M-Pesa number that EasyLocker pays you on was changed. If nobody in your business did"
        " this, call us today. A new number is not used in its first days."
    ),
    Notice.PASSWORD_CHANGED: (
        "Your EasyLocker email and password were changed. If this was not you, contact support."
    ),
    Notice.EMAIL_NOT_ACCEPTED: (
        "Your EasyLocker email and password were not changed, because this email address cannot"
        " be used for your account. Try another address or contact support."
    ),
    Notice.PHONE_ON_HOLD: (
        "Your work phone in EasyLocker is on hold, so it checks no codes for now. Somebody calls"
        " you within a day to hear your side, and you can call us first. Keep the parcels you"
        " have safe. What you recorded before is not lost: open the app where there is network."
    ),
    Notice.TERMS_WILL_CHANGE: (
        "What your shop is paid for each parcel, or how many it takes, will change. Open EasyLocker"
        " to see the new terms and the day they start. Call us if you do not agree."
    ),
    Notice.EMERGENCY_ADMIN: (
        "Somebody with access to the EasyLocker server made a system administrator without a"
        " second person. If you do not know about this, call your colleagues now."
    ),
    Notice.MANY_PARCELS: (
        "A colleague looked at far more parcels than usual in EasyLocker. Look at the"
        " notices on the staff page, and ask them why."
    ),
    Notice.NEW_APPROVER: (
        "Two colleagues gave somebody the role of administrator or operations in EasyLocker. Look"
        " at the notices on the staff page, and ask them about it if you did not expect it."
    ),
    Notice.MADE_ANSWERABLE: (
        "EasyLocker wrote down that you or your shop have a parcel, after a record was lost. Open"
        " the app to see which one. If you never had it, say so there or call us. You pay nothing"
        " for it until somebody else has looked at it."
    ),
    Notice.TILL_CHANGED: (
        "The till or Pochi number your buyers pay on delivery was set or changed in EasyLocker."
        " If you do not know about this, contact support now."
    ),
}
