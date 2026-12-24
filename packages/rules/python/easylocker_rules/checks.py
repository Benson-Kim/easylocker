from collections.abc import Collection

from easylocker_rules.errors import InvalidRuleInputError

MAX_SAFE_INTEGER = 2**53 - 1


def require_integer(value: object, minimum: int = 0, maximum: int = MAX_SAFE_INTEGER) -> None:
    if type(value) is not int or not minimum <= value <= maximum:
        raise InvalidRuleInputError("a number is missing, not whole or out of range")


def require_flag(value: object) -> None:
    if type(value) is not bool:
        raise InvalidRuleInputError("a yes/no value is missing")


def require_member(value: object, allowed: Collection[str]) -> None:
    if value not in allowed:
        raise InvalidRuleInputError("a value is not one of the known names")
