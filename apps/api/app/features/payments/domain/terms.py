from dataclasses import dataclass, field
from enum import Enum
from uuid import UUID

from app.features.payments.domain.errors import InvalidPaymentError
from app.features.payments.domain.money import Money

_LONGEST_ACCOUNT_REFERENCE = 20


class Direction(str, Enum):
    IN = "in"
    OUT = "out"


class PaymentKind(str, Enum):
    CARRIAGE = "carriage"
    STORAGE_EXTENSION = "storage_extension"
    SUBSCRIPTION = "subscription"
    SITE_RENT = "site_rent"
    PENALTY = "penalty"
    REFUND = "refund"
    COMPENSATION = "compensation"
    """What a claim decided for lost or broken goods. It cannot be taken back."""


class SubjectKind(str, Enum):
    PARCEL = "parcel"
    STORAGE_EXTENSION = "storage_extension"
    INVOICE = "invoice"
    FEE_BILL = "fee_bill"
    FEE_TOPUP = "fee_topup"
    CLAIM = "claim"


class PaymentMethod(str, Enum):
    MPESA_STK = "mpesa_stk"
    MPESA_PAYBILL = "mpesa_paybill"
    MPESA_PAYOUT = "mpesa_payout"
    BANK_TRANSFER = "bank_transfer"
    CARD = "card"


_GO_OUT = frozenset({PaymentKind.REFUND, PaymentKind.COMPENSATION})
_STARTED_BY_PAYER = frozenset({PaymentMethod.MPESA_PAYBILL, PaymentMethod.BANK_TRANSFER})
_WHOLE_UNITS_ONLY = frozenset({PaymentMethod.MPESA_STK, PaymentMethod.MPESA_PAYBILL})


@dataclass(frozen=True)
class PaymentSubject:
    """The one thing being paid for. A storage extension is its own subject, not its parcel."""

    kind: SubjectKind
    id: UUID


@dataclass(frozen=True)
class PaymentTerms:
    """Everything fixed when the payment is created."""

    subject: PaymentSubject
    kind: PaymentKind
    direction: Direction
    money: Money
    method: PaymentMethod
    provider: str
    idempotency_key: str
    payer_phone: str | None = field(default=None, repr=False)
    account_reference: str | None = None
    refund_of: UUID | None = None
    payee_phone: str | None = field(default=None, repr=False)

    def __post_init__(self) -> None:
        if self.money.is_zero():
            raise InvalidPaymentError("a payment must be more than zero")
        if not self.idempotency_key or not self.provider:
            raise InvalidPaymentError("a payment needs an idempotency key and a provider")
        goes_out = self.kind in _GO_OUT
        if goes_out != (self.direction is Direction.OUT) or (self.kind is PaymentKind.REFUND) != (
            self.refund_of is not None
        ):
            raise InvalidPaymentError("only a refund of a payment or a claim sends money out")
        if (self.kind is PaymentKind.COMPENSATION) != (self.payee_phone is not None):
            raise InvalidPaymentError("only what a claim decided goes to a number we were given")
        if not goes_out:
            self._require_collectable()

    @property
    def payer_starts(self) -> bool:
        """The payer types the amount and our reference. We send no prompt."""
        return self.direction is Direction.IN and self.method in _STARTED_BY_PAYER

    def _require_collectable(self) -> None:
        is_extension = self.kind is PaymentKind.STORAGE_EXTENSION
        if is_extension != (self.subject.kind is SubjectKind.STORAGE_EXTENSION):
            raise InvalidPaymentError("a storage extension is paid for as its own subject")
        if self.method in _WHOLE_UNITS_ONLY and not self.money.is_whole():
            raise InvalidPaymentError("this method takes whole units only")
        reference = self.account_reference or ""
        if self.payer_starts and not 1 <= len(reference) <= _LONGEST_ACCOUNT_REFERENCE:
            raise InvalidPaymentError("the payer needs an account reference to type")
