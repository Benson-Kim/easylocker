from app.shared.ports import Topic

PROMPT_DUE = Topic("payments.prompt_due")
"""A prompt has to go to the payer's phone. The subject is the payment, here and below."""

QUERY_DUE = Topic("payments.query_due")
"""Something was said about a payment, and the provider has to be asked whether it is so."""

SWEEP_DUE = Topic("payments.sweep_due")
"""It is time to read the provider's list of money again. The subject is the sweep."""

REFUND_DUE = Topic("payments.refund_due")
"""Money has to go back through the provider. The subject is the refund's own payment."""

PAYOUT_DUE = Topic("payments.payout_due")
"""What a claim decided has to be sent. The subject is the payout's own payment."""

REFUNDED = Topic("payments.refunded")
"""Money went back. For the seller, who notices first when it should not have. The subject is the
refund order."""

FEE_SETTLED = Topic("payments.fee_settled")
"""The provider confirmed the money for a bill. One message for each parcel on it, which is the
subject."""
