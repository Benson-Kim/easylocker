import re
from collections.abc import Callable, Mapping
from types import MappingProxyType
from typing import Literal

from easylocker_rules.errors import InvalidRuleInputError

PartyType = Literal["individual", "business"]
IdentifierKind = Literal["KRA_PIN", "BUSINESS_REGISTRATION", "CNP", "CUI"]
Validator = Callable[[str], str | None]

_LOWER = re.compile(r"[a-z]")

_KE_REGISTRATION = re.compile(
    r"(?:PVT|PLC|CLG|LLP|BN)-[A-Z0-9]{6,8}|(?:CPR|BN|LLP)/[0-9]{4}/[0-9]{1,7}|C\.[0-9]{1,7}"
)

_CNP = re.compile(r"[1-9][0-9]{12}")
_CNP_WEIGHTS = (2, 7, 9, 1, 4, 6, 3, 5, 8, 2, 7, 9)
_CNP_CENTURIES: Mapping[str, tuple[int, ...]] = MappingProxyType(
    {
        "1": (1900,),
        "2": (1900,),
        "3": (1800,),
        "4": (1800,),
        "5": (2000,),
        "6": (2000,),
        "7": (1900, 2000),
        "8": (1900, 2000),
        "9": (1900, 2000),
    }
)

_CUI = re.compile(r"(?:RO)?([1-9][0-9]{1,9})")
_CUI_WEIGHTS = (7, 5, 3, 2, 1, 7, 5, 3, 2)


def _pattern(pattern: re.Pattern[str]) -> Validator:
    return lambda value: value if pattern.fullmatch(value) else None


def _days_in_month(year: int, month: int) -> int:
    if month == 2:
        leap = year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)
        return 29 if leap else 28
    return 30 if month in (4, 6, 9, 11) else 31


def _is_date(year: int, month: int, day: int) -> bool:
    return 1 <= month <= 12 and 1 <= day <= _days_in_month(year, month)


def _weighted_sum(digits: str, weights: tuple[int, ...]) -> int:
    return sum(int(digit) * weight for digit, weight in zip(digits, weights, strict=True))


def _cnp(value: str) -> str | None:
    if not _CNP.fullmatch(value):
        return None
    year, month, day = int(value[1:3]), int(value[3:5]), int(value[5:7])
    if not any(_is_date(century + year, month, day) for century in _CNP_CENTURIES[value[0]]):
        return None
    remainder = _weighted_sum(value[:12], _CNP_WEIGHTS) % 11
    return value if int(value[12]) == (1 if remainder == 10 else remainder) else None


def _cui(value: str) -> str | None:
    match = _CUI.fullmatch(value)
    if match is None:
        return None
    digits = match.group(1)
    check = _weighted_sum(digits[:-1].zfill(9), _CUI_WEIGHTS) * 10 % 11 % 10
    return digits if int(digits[-1]) == check else None


_REGISTRY: Mapping[tuple[str, PartyType], Mapping[IdentifierKind, Validator]] = MappingProxyType(
    {
        ("KE", "individual"): {"KRA_PIN": _pattern(re.compile(r"A[0-9]{9}[A-Z]"))},
        ("KE", "business"): {
            "KRA_PIN": _pattern(re.compile(r"P[0-9]{9}[A-Z]")),
            "BUSINESS_REGISTRATION": _pattern(_KE_REGISTRATION),
        },
        ("RO", "individual"): {"CNP": _cnp},
        ("RO", "business"): {"CUI": _cui},
    }
)


def _validators(country: str, party_type: PartyType) -> Mapping[IdentifierKind, Validator]:
    validators = _REGISTRY.get((country, party_type))
    if validators is None:
        raise InvalidRuleInputError("no identifiers are registered for this country and party type")
    return validators


def identifier_kinds(country: str, party_type: PartyType) -> tuple[IdentifierKind, ...]:
    return tuple(_validators(country, party_type))


def normalise_identifier(
    country: str, party_type: PartyType, kind: IdentifierKind, value: str
) -> str | None:
    validator = _validators(country, party_type).get(kind)
    if validator is None:
        raise InvalidRuleInputError("this party type does not use this kind of identifier")
    return validator(_LOWER.sub(lambda letter: letter.group().upper(), value.replace(" ", "")))
