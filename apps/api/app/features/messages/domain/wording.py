"""What fits into one SMS, and what may stand in it."""

import re
import unicodedata

BASIC = frozenset(
    "@£$¥èéùìòÇ\nØø\rÅåΔ_ΦΓΛΩΠΨΣΘΞÆæßÉ !\"#¤%&'()*+,-./0123456789:;<=>?"
    "¡ABCDEFGHIJKLMNOPQRSTUVWXYZÄÖÑÜ§¿abcdefghijklmnopqrstuvwxyzäöñüà"
)
"""The GSM 7-bit default alphabet of 3GPP TS 23.038."""
EXTENDED = frozenset("\f^{}\\[~]|€")
ONE_PART, EACH_PART = 160, 153
ONE_PART_UNICODE, EACH_PART_UNICODE = 70, 67
LONGEST_NAME = 20
KEPT_DIGITS = 3

_ALIKE = {
    0x2018: "'",
    0x2019: "'",
    0x60: "'",
    0x201C: '"',
    0x201D: '"',
    0x2013: "-",
    0x2014: "-",
    0x2026: "...",
}
"""Curly quotes, dashes and dots. One of them alone would turn a message into two."""
_NOT_IN_A_NAME = re.compile(r"[^A-Za-z0-9&' -]+")
_LONG_NUMBER = re.compile(rf"\d(?:[ -]?\d){{{KEPT_DIGITS},}}")
_LINK_WORDS = re.compile(r"(?i)\b(?:https?|www|bit ly|tinyurl|wa me)\b")


def is_gsm(text: str) -> bool:
    return all(letter in BASIC or letter in EXTENDED for letter in text)


def septets(text: str) -> int:
    return sum(2 if letter in EXTENDED else 1 for letter in text)


def parts_of(text: str) -> int:
    """How many messages the network bills. One letter outside the alphabet changes them all."""
    if is_gsm(text):
        length, one, each = septets(text), ONE_PART, EACH_PART
    else:
        length = len(text.encode("utf-16-be")) // 2
        one, each = ONE_PART_UNICODE, EACH_PART_UNICODE
    return 1 if length <= one else -(-length // each)


def plain(text: str) -> str:
    """The same words in letters that every phone shows and that count as one."""
    simple = unicodedata.normalize("NFKD", " ".join(text.translate(_ALIKE).split()))
    return "".join(letter for letter in simple if letter in BASIC and letter not in "%_@")


def safe_name(text: str, longest: int = LONGEST_NAME) -> str:
    """A name that somebody typed, for the start of a message that people have to trust. It cannot
    carry a link, a phone number or a till, and it is cut between words. Empty when nothing is
    left."""
    name = _NOT_IN_A_NAME.sub(" ", plain(text))
    name = _LONG_NUMBER.sub(" ", _LINK_WORDS.sub(" ", name))
    name = " ".join(name.split()).strip("-' ")
    if len(name) <= longest:
        return name
    cut = name[: longest + 1].rsplit(" ", 1)[0]
    return (cut if len(cut) <= longest else name[:longest]).rstrip("-'& ")
