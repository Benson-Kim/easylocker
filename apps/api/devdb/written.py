import re
from collections.abc import Iterable
from logging import LogRecord

_RANDOM = re.compile(
    r"(?<![0-9a-f])"
    r"(?:[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}|[0-9a-f]{32,}|[0-9]{13})"
    r"(?![0-9a-f])"
    r"|(?<=:[0-9]{2})\.[0-9]+"
)
_MEASURED = {"created", "msecs", "relativeCreated", "thread", "process"}


def without_random(text: str) -> str:
    """Leaves out ids, hashes, tracking numbers and fractions of a second. Any of them can contain
    the few digits of a code, a till or a phone that a test says are nowhere in the text."""
    return _RANDOM.sub("#", text)


def logged(records: Iterable[LogRecord]) -> str:
    """All that a program said in these records, without when and in which process it did."""
    return str(
        [
            {name: value for name, value in vars(record).items() if name not in _MEASURED}
            for record in records
        ]
    )
