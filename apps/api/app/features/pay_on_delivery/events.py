from app.shared.ports import Topic

SELLER_REMINDER_DUE = Topic("pay_on_delivery.seller_reminder_due")
"""A recipient says they paid, and the seller has not answered. The subject is the parcel, here
and below."""

RECIPIENT_MUST_CHOOSE = Topic("pay_on_delivery.recipient_must_choose")
"""Still no answer. The recipient can wait or leave, and loses no time to collect."""

SELLER_ANSWERED = Topic("pay_on_delivery.seller_answered")
"""Confirmed, disputed or waived. A listener reads the record as it is now. Whatever tells the
device that holds the parcel listens here."""
