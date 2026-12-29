"""What a payer types as the account number at our PayBill."""

import re
from collections.abc import Callable

from easylocker_rules import check_digit

RANDOM_DIGITS = 9

_TYPED = re.compile(r"[\s.\-/]")
_FORMAT = re.compile(rf"[1-9][0-9]{{{RANDOM_DIGITS}}}")


def new_reference(random_below: Callable[[int], int]) -> str:
    """Digits only, because a basic phone types nothing else easily. The last one is a check digit,
    so that a slip never names the bill of somebody else. It never begins with 0, as every phone
    number does that people type here by mistake."""
    others = (str(random_below(10)) for _ in range(RANDOM_DIGITS - 1))
    body = "".join((str(1 + random_below(9)), *others))
    return f"{body}{check_digit(body)}"


def read_reference(typed: str) -> str | None:
    """None when it cannot be one of ours. Nothing is guessed."""
    digits = _TYPED.sub("", typed)
    return digits if _FORMAT.fullmatch(digits) and check_digit(digits) == 0 else None
