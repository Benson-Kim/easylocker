from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from typing import Any, Protocol, TypeVar

from app.shared.errors import ValidationFailed
from app.shared.money import Money, require_currency

T_co = TypeVar("T_co", covariant=True)


class InvalidSettingValue(ValidationFailed):
    code = "invalid_setting_value"


class ValueRule(Protocol[T_co]):
    """Turns stored or sent JSON into a value, or raises InvalidSettingValue."""

    @property
    def kind(self) -> str: ...

    @property
    def minimum(self) -> int | None: ...

    @property
    def maximum(self) -> int | None: ...

    def parse(self, raw: Any) -> T_co: ...


@dataclass(frozen=True)
class WholeNumber:
    minimum: int
    maximum: int
    kind: str = "whole_number"

    def parse(self, raw: Any) -> int:
        if type(raw) is not int or not self.minimum <= raw <= self.maximum:
            raise InvalidSettingValue(f"Send a whole number from {self.minimum} to {self.maximum}.")
        return raw


@dataclass(frozen=True)
class Switch:
    kind: str = "switch"
    minimum: None = None
    maximum: None = None

    def parse(self, raw: Any) -> bool:
        if type(raw) is not bool:
            raise InvalidSettingValue("Send true or false.")
        return raw


@dataclass(frozen=True)
class CurrencyCode:
    kind: str = "currency"
    minimum: None = None
    maximum: None = None

    def parse(self, raw: Any) -> str:
        if not isinstance(raw, str):
            raise InvalidSettingValue("Send a currency as three capital letters.")
        require_currency(raw)
        return raw


@dataclass(frozen=True)
class LicenceClasses:
    """Classes of a driving licence sent as text, such as "A3" or "B1,B3"."""

    known: frozenset[str]
    kind: str = "licence_classes"
    minimum: None = None
    maximum: None = None

    def parse(self, raw: Any) -> tuple[str, ...]:
        classes = tuple(raw.split(",")) if isinstance(raw, str) else ()
        if not classes or len(set(classes)) != len(classes) or not self.known.issuperset(classes):
            raise InvalidSettingValue(
                f"Send classes with commas between them, out of {', '.join(sorted(self.known))}."
            )
        return classes


@dataclass(frozen=True)
class Amount:
    """An amount sent as text, such as "5000.00", so that no float ever holds money."""

    kind: str = "amount"
    minimum: None = None
    maximum: None = None

    def parse(self, raw: Any) -> Decimal:
        if not isinstance(raw, str) or len(raw) > 20:
            raise InvalidSettingValue('Send an amount as text, such as "5000.00".')
        try:
            return Money(Decimal(raw), "KES").amount
        except InvalidOperation:
            raise InvalidSettingValue('Send an amount as text, such as "5000.00".') from None
