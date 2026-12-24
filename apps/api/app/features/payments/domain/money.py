import re
from dataclasses import dataclass
from decimal import Decimal

from app.features.payments.domain.errors import InvalidPaymentError

_CENT = Decimal("0.01")
_LARGEST = Decimal("9999999999.99")
_CURRENCY = re.compile(r"[A-Z]{3}")


@dataclass(frozen=True)
class Money:
    amount: Decimal
    currency: str

    def __post_init__(self) -> None:
        if type(self.amount) is not Decimal or not self.amount.is_finite():
            raise InvalidPaymentError("an amount must be a finite decimal")
        if not 0 <= self.amount <= _LARGEST:
            raise InvalidPaymentError("an amount is out of range")
        if self.amount != self.amount.quantize(_CENT):
            raise InvalidPaymentError("an amount has more than two decimal places")
        if type(self.currency) is not str or not _CURRENCY.fullmatch(self.currency):
            raise InvalidPaymentError("a currency must be three capital letters")

    @classmethod
    def zero(cls, currency: str) -> "Money":
        return cls(Decimal(0), currency)

    def is_zero(self) -> bool:
        return self.amount == 0

    def is_whole(self) -> bool:
        return self.amount == self.amount.to_integral_value()

    def plus(self, other: "Money") -> "Money":
        self._require_same_currency(other)
        return Money(self.amount + other.amount, self.currency)

    def less(self, other: "Money") -> "Money":
        """Never below zero."""
        self._require_same_currency(other)
        return Money(max(self.amount - other.amount, Decimal(0)), self.currency)

    def exceeds(self, other: "Money") -> bool:
        self._require_same_currency(other)
        return self.amount > other.amount

    def _require_same_currency(self, other: "Money") -> None:
        if self.currency != other.currency:
            raise InvalidPaymentError("the currencies differ")
