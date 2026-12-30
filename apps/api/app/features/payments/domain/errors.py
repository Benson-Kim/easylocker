class PaymentError(Exception):
    """Messages never carry a phone number, a reference or an amount."""

    code = "payment_error"


class InvalidPaymentError(PaymentError):
    code = "invalid_payment"


class ProviderMismatchError(PaymentError):
    code = "provider_mismatch"


class IdempotencyKeyReusedError(PaymentError):
    code = "idempotency_key_reused"


class PromptUnresolvedError(PaymentError):
    code = "prompt_unresolved"


class AlreadyPaidError(PaymentError):
    code = "already_paid"


class NotRefundableError(PaymentError):
    code = "not_refundable"


class RefundAlreadyRequestedError(PaymentError):
    code = "refund_already_requested"


class PromptAlreadySentError(PaymentError):
    code = "prompt_already_sent"


class AmountDisputedError(PaymentError):
    code = "amount_disputed"


class ReceiptMissingError(PaymentError):
    code = "receipt_missing"


class NothingHeldError(PaymentError):
    code = "nothing_held"


class RefundTooLargeError(PaymentError):
    code = "refund_too_large"


class BillNotOpenError(PaymentError):
    code = "bill_not_open"


class SamePersonError(PaymentError):
    code = "same_person"


class RefundSettledError(PaymentError):
    code = "refund_settled"


class NotReturnableYetError(PaymentError):
    code = "not_returnable_yet"
