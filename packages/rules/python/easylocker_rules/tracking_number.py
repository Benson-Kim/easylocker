import re
from collections.abc import Callable

from easylocker_rules.errors import InvalidRuleInputError
from easylocker_rules.text import clean_pasted

RANDOM_DIGITS = 12

_FORMAT = re.compile(rf"[0-9]{{{RANDOM_DIGITS + 1}}}")
_SEPARATORS = re.compile(r"[ -]")

_DAMM = (
    (0, 3, 1, 7, 5, 9, 8, 6, 4, 2),
    (7, 0, 9, 2, 1, 5, 4, 8, 6, 3),
    (4, 2, 0, 6, 8, 7, 1, 3, 5, 9),
    (1, 7, 5, 0, 9, 8, 3, 4, 2, 6),
    (6, 1, 2, 3, 0, 4, 5, 9, 7, 8),
    (3, 6, 7, 4, 2, 0, 9, 5, 8, 1),
    (5, 8, 6, 9, 7, 2, 0, 1, 3, 4),
    (8, 9, 4, 5, 3, 6, 2, 0, 1, 7),
    (9, 4, 3, 8, 6, 1, 7, 2, 0, 5),
    (2, 5, 8, 1, 4, 3, 6, 7, 9, 0),
)


def _damm(digits: str) -> int:
    state = 0
    for digit in digits:
        state = _DAMM[state][int(digit)]
    return state


def generate_tracking_number(random_below: Callable[[int], int]) -> str:
    """`random_below(n)` must return a cryptographically random integer in [0, n)."""
    drawn = [random_below(10) for _ in range(RANDOM_DIGITS)]
    if any(type(digit) is not int or not 0 <= digit <= 9 for digit in drawn):
        raise InvalidRuleInputError("the random source returned a value outside its range")
    body = "".join(str(digit) for digit in drawn)
    return f"{body}{_damm(body)}"


def parse_tracking_number(text: str) -> str | None:
    compact = _SEPARATORS.sub("", clean_pasted(text))
    if not _FORMAT.fullmatch(compact) or _damm(compact) != 0:
        return None
    return compact
