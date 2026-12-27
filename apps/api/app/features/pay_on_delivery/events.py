from app.shared.ports import Topic

SELLER_ASKED = Topic("pay_on_delivery.seller_asked")
"""A recipient has just said that they paid. One message for each person who can answer. It names
them, and which claim it was."""

SELLER_REMINDER_DUE = Topic("pay_on_delivery.seller_reminder_due")
"""A recipient says they paid, and the seller has not answered. The subject is the parcel, here
and below."""

RECIPIENT_MUST_CHOOSE = Topic("pay_on_delivery.recipient_must_choose")
"""Still no answer. The recipient can wait or leave, and loses no time to collect."""

WAIT_ENDED = Topic("pay_on_delivery.wait_ended")
"""The seller was not reached in time. The time to collect goes on, and nothing was released."""

SETTLEMENT_OPENED = Topic("pay_on_delivery.settlement_opened")
"""The parcel ended without a delivery and the money may be with the seller. Both sides hear it."""

SELLER_SAID_REPAID = Topic("pay_on_delivery.seller_said_repaid")
"""The recipient is told, so that they can say when it did not come."""

SELLER_ANSWERED = Topic("pay_on_delivery.seller_answered")
"""Confirmed, disputed or waived. A listener reads the record as it is now. Whatever tells the
device that holds the parcel listens here."""
