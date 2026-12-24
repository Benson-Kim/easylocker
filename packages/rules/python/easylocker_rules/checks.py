from collections.abc import Collection

from easylocker_rules.errors import InvalidRuleInputError

MAX_SAFE_INTEGER = 2**53 - 1


def require_integer(value: object, minimum: int = 0, maximum: int = MAX_SAFE_INTEGER) -> None:
    """Accepts 1.0 as 1, as JSON does and as JavaScript cannot avoid. Convert before formatting."""
    whole = type(value) is int or (isinstance(value, float) and value.is_integer())
    if not whole or not minimum <= value <= maximum:  # type: ignore[operator]
        raise InvalidRuleInputError("a number is missing, not whole or out of range")


def require_string(value: object) -> None:
    if type(value) is not str:
        raise InvalidRuleInputError("a text value is missing")


def require_id(value: object) -> None:
    if type(value) is not str or value == "":
        raise InvalidRuleInputError("an id is missing")


def require_optional_id(value: object) -> None:
    if value is not None:
        require_id(value)


def require_flag(value: object) -> None:
    if type(value) is not bool:
        raise InvalidRuleInputError("a yes/no value is missing")


def require_member(value: object, allowed: Collection[str]) -> None:
    if value not in allowed:
        raise InvalidRuleInputError("a value is not one of the known names")
