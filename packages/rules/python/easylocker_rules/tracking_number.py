import re
from collections.abc import Callable

from easylocker_rules.checks import require_integer, require_string
from easylocker_rules.text import clean_pasted

RANDOM_DIGITS = 12

_FORMAT = re.compile(rf"[0-9]{{{RANDOM_DIGITS + 1}}}")
_SEPARATORS = re.compile(r"[ -]")
_GROUP = re.compile(r"[0-9]+")
_BETWEEN_GROUPS = re.compile(r"[ \r\n-]{1,3}")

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
    for digit in drawn:
        require_integer(digit, maximum=9)
    body = "".join(str(int(digit)) for digit in drawn)
    return f"{body}{_damm(body)}"


def parse_tracking_number(text: str) -> str | None:
    require_string(text)
    compact = _SEPARATORS.sub("", clean_pasted(text))
    if not _FORMAT.fullmatch(compact) or _damm(compact) != 0:
        return None
    return compact


def find_tracking_number(text: str) -> str | None:
    """The one tracking number in a pasted message. None when there is none, or more than one."""
    require_string(text)
    cleaned = clean_pasted(text)
    groups = list(_GROUP.finditer(cleaned))
    found = set()
    for first, start in enumerate(groups):
        digits, end = start.group(), start.end()
        for group in groups[first + 1 :]:
            joined = _BETWEEN_GROUPS.fullmatch(cleaned, end, group.start())
            if len(digits) > RANDOM_DIGITS or joined is None:
                break
            digits, end = digits + group.group(), group.end()
        if _FORMAT.fullmatch(digits) and _damm(digits) == 0:
            found.add(digits)
    return found.pop() if len(found) == 1 else None
