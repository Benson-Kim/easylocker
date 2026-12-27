import re
import unicodedata

_COMPANY_FORMS = frozenset({"limited", "ltd", "plc", "llp", "company", "co", "the", "and"})
_WORDS = re.compile(r"[a-z0-9]+")


def _words(name: str) -> list[str]:
    plain = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    return _WORDS.findall(plain.replace("'", ""))


def is_same_business(one: str, other: str) -> bool:
    """Spelled with other spaces, points or forms of company, and in nothing else."""
    first, second = (
        "".join(word for word in _words(name) if word not in _COMPANY_FORMS)
        for name in (one, other)
    )
    return bool(first) and first == second


def is_same_person(one: str, other: str) -> bool:
    """Two names in common at least, in any order, and no name of the shorter one missing in the
    longer: people leave a middle name out."""
    first, second = set(_words(one)), set(_words(other))
    shorter, longer = sorted((first, second), key=len)
    return len(shorter) >= 2 and shorter <= longer


def number_key(number: str) -> str:
    """The same number however it is typed."""
    plain = unicodedata.normalize("NFKC", number).upper()
    return "".join(sign for sign in plain if sign.isalnum())
