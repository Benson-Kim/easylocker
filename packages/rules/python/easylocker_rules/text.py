import re

_INVISIBLE = re.compile("[\u200b-\u200f\u202a-\u202e\u2060\u2066-\u2069\ufeff]")
_DASHES = re.compile("[\u2010-\u2015\u2212]")
_SPACES = re.compile("[\u00a0\u2007\u202f]")
_LOWER = re.compile(r"[a-z]")


def clean_pasted(text: str) -> str:
    """Drop direction marks and turn typographic dashes and spaces into plain ones."""
    return _SPACES.sub(" ", _DASHES.sub("-", _INVISIBLE.sub("", text)))


def ascii_upper(text: str) -> str:
    return _LOWER.sub(lambda letter: letter.group().upper(), text)
