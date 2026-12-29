import re
from dataclasses import dataclass
from decimal import Decimal

from app.shared.errors import ValidationFailed

_CURRENCY = re.compile(r"[A-Z]{3}")
_LIMIT = Decimal(10) ** 10
_CENT = Decimal("0.01")


WHOLE_ONLY = frozenset({"KES"})
"""Sellers pay by M-Pesa, which takes no cents, so a price with some could not be paid at all."""


def has_cents(money: "Money") -> bool:
    """In a currency where nobody can pay them."""
    whole = money.amount.to_integral_value()
    return money.currency in WHOLE_ONLY and money.amount != whole


def require_currency(value: str) -> None:
    if not _CURRENCY.fullmatch(value):
        raise ValidationFailed("A currency is three capital letters.", code="invalid_currency")


@dataclass(frozen=True)
class Money:
    """An amount of 0 or more, exact to two decimals, in one currency."""

    amount: Decimal
    currency: str

    def __post_init__(self) -> None:
        if not isinstance(self.amount, Decimal) or not self.amount.is_finite():
            raise ValidationFailed("An amount is an exact decimal.", code="invalid_amount")
        if not 0 <= self.amount < _LIMIT or self.amount != self.amount.quantize(_CENT):
            raise ValidationFailed(
                "An amount is 0 or more, with at most two decimals.", code="invalid_amount"
            )
        require_currency(self.currency)
        object.__setattr__(self, "amount", abs(self.amount.quantize(_CENT)))

    @classmethod
    def zero(cls, currency: str) -> "Money":
        return cls(Decimal(0), currency)

    def __add__(self, other: "Money") -> "Money":
        if self.currency != other.currency:
            raise ValueError("amounts in different currencies cannot be added")
        return Money(self.amount + other.amount, self.currency)
