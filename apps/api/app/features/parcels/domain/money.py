import re
from dataclasses import dataclass
from decimal import Decimal

from app.features.parcels.domain.errors import InvalidParcelDataError

_CURRENCY = re.compile(r"[A-Z]{3}")
_LIMIT = Decimal(10) ** 10


@dataclass(frozen=True)
class Money:
    amount: Decimal
    currency: str

    def __post_init__(self) -> None:
        if not isinstance(self.amount, Decimal) or not self.amount.is_finite():
            raise InvalidParcelDataError("an amount must be a finite decimal")
        if not 0 <= self.amount < _LIMIT or self.amount != round(self.amount, 2):
            raise InvalidParcelDataError("an amount must be 0 or more, with at most two decimals")
        if not _CURRENCY.fullmatch(self.currency):
            raise InvalidParcelDataError("a currency is three capital letters")
        object.__setattr__(self, "amount", abs(self.amount.quantize(Decimal("0.01"))))

    @classmethod
    def zero(cls, currency: str) -> "Money":
        return cls(Decimal(0), currency)

    @property
    def is_zero(self) -> bool:
        return self.amount == 0

    def __add__(self, other: "Money") -> "Money":
        self._require_same_currency(other)
        return Money(self.amount + other.amount, self.currency)

    def covers(self, due: "Money") -> bool:
        self._require_same_currency(due)
        return self.amount >= due.amount

    def _require_same_currency(self, other: "Money") -> None:
        if self.currency != other.currency:
            raise InvalidParcelDataError("amounts are in different currencies")
