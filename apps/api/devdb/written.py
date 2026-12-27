import re

_RANDOM = re.compile(
    r"(?<![0-9a-f])"
    r"(?:[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}|[0-9a-f]{32,}|[0-9]{13})"
    r"(?![0-9a-f])"
    r"|(?<=:[0-9]{2})\.[0-9]+"
)


def without_random(text: str) -> str:
    """Leaves out ids, hashes, tracking numbers and fractions of a second. Any of them can contain
    the few digits of a code, a till or a phone that a test says are nowhere in the text."""
    return _RANDOM.sub("#", text)
