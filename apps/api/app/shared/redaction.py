import re
from collections.abc import Mapping
from typing import Any

from app.shared.secret import MASK, Secret
from app.shared.sensitive import is_sensitive_name

REDACTED = MASK
TOO_DEEP = "[too deep]"
TRUNCATED = "[truncated]"
MAX_TEXT = 4096
MAX_DEPTH = 6
MAX_ITEMS = 200

_HARMLESS = re.compile(
    r"""(?ix)
    (?<![\w-]) [0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12} (?![\w-])
    | (?<![\w-]) (?=\d{0,31}[a-f]) [0-9a-f]{32} (?![\w-])
    | (?<![\w-]) \d{4}-\d{2}-\d{2} (?: [T\ ] \d{2}:\d{2}
        (?: :\d{2} (?:\.\d{1,9})? )? (?: Z | [+-]\d{2}:?\d{2} )? )? (?![\w-])
    | (?<=",\ ) line\ \d{1,6} (?=,\ in\ |\s|$)
    """
)
_HEADER = re.compile(r"(?im)\b((?:set-)?cookie|(?:proxy-)?authorization)\b(\W{1,10})[^\n]*")
_ROW_DETAIL = re.compile(r"(?is)\bDETAIL:.*")
_LABELLED = re.compile(
    r"""(?x)
    (?<![\w-]) ([A-Za-z][\w-]{0,80})
    (["'\])]{0,3} \s{0,20} [:=] \s{0,20} \(?)
    ( \[redacted\] | "[^"\n]{0,1000}"? | '[^'\n]{0,1000}'? | [^\s"',;&)\]}]{1,1000} )
    """
)
_SPOKEN = re.compile(
    r"""(?ix)
    \b (\w{0,20}(?:codes?|otp|pin|password|passcode|token|secret))
    (\s{1,5} (?:(?:is|was)\s{1,5})?) ([^\s"',;&()]{1,200})
    """
)
_SHAPES = (
    re.compile(r"(?i)\b(?:bearer|basic|digest)\s{1,5}[^\s\"',;]{1,2000}"),
    re.compile(r"\bey[A-Za-z0-9][\w-]{3,2000}\.[\w.-]{1,4000}"),
    re.compile(r"\b(?:sk|pk|rk|whsec)_\w{4,200}"),
    re.compile(r"(?<=://)[^/\s:@]{0,200}:[^/\s@]{1,200}(?=@)"),
    re.compile(r"(?<![\w.+-])[\w.+-]{1,64}@[\w-]{1,63}(?:\.[\w-]{1,63}){1,4}"),
    re.compile(r"(?i)\b[AP][ .-]?\d{9}[ .-]?[A-Z]\b"),
)
_SQLSTATE = re.compile(r"[0-9A-Z]{5}")
_NUMBER = re.compile(r"(?<!\w)[+(]{0,2}\d(?:[ .()-]{0,3}\d){3,}")


def redact_text(value: str) -> str:
    """Replaces what looks like a code, credential, phone or tax id.

    An unlabelled code made of letters cannot be recognised by shape: wrap codes in Secret.
    """
    cut = len(value) > MAX_TEXT
    value = value[:MAX_TEXT]
    value = _ROW_DETAIL.sub(f"DETAIL: {REDACTED}", value)
    value = _HEADER.sub(rf"\1\2{REDACTED}", value)
    kept: list[str] = []
    position = 0
    for harmless in _HARMLESS.finditer(value):
        kept.append(_redact_part(value[position : harmless.start()]))
        kept.append(harmless.group())
        position = harmless.end()
    kept.append(_redact_part(value[position:]))
    return "".join(kept) + (TRUNCATED if cut else "")


def _redact_part(value: str) -> str:
    value = _NUMBER.sub(REDACTED, value)
    value = _LABELLED.sub(_redact_labelled, value)
    value = _SPOKEN.sub(_redact_spoken, value)
    for shape in _SHAPES:
        value = shape.sub(REDACTED, value)
    return value


def _redact_labelled(match: re.Match[str]) -> str:
    label, separator, _ = match.groups()
    return f"{label}{separator}{REDACTED}" if is_sensitive_name(label) else match.group()


def _redact_spoken(match: re.Match[str]) -> str:
    label, separator, value = match.groups()
    stated = separator.strip() != ""
    if is_sensitive_name(label) and (stated or any(letter.isdigit() for letter in value)):
        return f"{label}{separator}{REDACTED}"
    return match.group()


class _Budget:
    def __init__(self) -> None:
        self.left = MAX_ITEMS

    def spend(self) -> bool:
        self.left -= 1
        return self.left >= 0


def redact(value: Any) -> Any:
    """Bounded in depth, item count and text length, so a cycle or a huge value cannot hang it."""
    return _redact(value, MAX_DEPTH, _Budget())


def _redact(value: Any, depth: int, budget: _Budget) -> Any:
    if value is None or isinstance(value, bool | float | int):
        return value
    if isinstance(value, Secret):
        return REDACTED
    if isinstance(value, Mapping):
        if depth == 0:
            return TOO_DEEP
        cleaned: dict[str, Any] = {}
        for key, item in value.items():
            if not budget.spend():
                cleaned[TRUNCATED] = True
                break
            name = str(key)[:MAX_TEXT]
            if name == "sqlstate" and _SQLSTATE.fullmatch(str(item)):
                cleaned[name] = item
            elif is_sensitive_name(name):
                cleaned[redact_text(name)] = REDACTED
            else:
                cleaned[redact_text(name)] = _redact(item, depth - 1, budget)
        return cleaned
    if isinstance(value, list | tuple | set | frozenset):
        if depth == 0:
            return TOO_DEEP
        listed: list[Any] = []
        for item in value:
            if not budget.spend():
                listed.append(TRUNCATED)
                break
            listed.append(_redact(item, depth - 1, budget))
        return listed
    return redact_text(str(value))
