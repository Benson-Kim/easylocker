import re
from dataclasses import dataclass, field
from datetime import datetime

LONGEST = 80
_LETTERS = r"[^\W\d_]"
_WORD = re.compile(rf"(?:{_LETTERS}\.)+|{_LETTERS}+(?:['\u2019-]{_LETTERS}+)*[.\u2019']?")
"""A dot stands after an initial or at the end, never inside, so no address is a name."""


class NotANameError(ValueError):
    pass


@dataclass(frozen=True)
class Collector:
    """Whom the recipient lets collect. The place compares the name with an ID and keeps neither."""

    name: str = field(repr=False)
    since: datetime


def name_as_on_an_id(typed: str) -> str:
    """Two words or more of letters, so that a phone number or a link cannot reach the shop."""
    words = typed.split()
    if not all(_WORD.fullmatch(word) for word in words):
        raise NotANameError
    if sum(len(word) > 1 for word in words) < 2 or len(" ".join(words)) > LONGEST:
        raise NotANameError
    return " ".join(words)
