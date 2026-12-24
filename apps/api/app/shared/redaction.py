import re
from collections.abc import Mapping
from typing import Any

REDACTED = "[redacted]"

SENSITIVE_WORDS = frozenset(
    {
        "authorization",
        "code",
        "codes",
        "cookie",
        "credential",
        "credentials",
        "msisdn",
        "otp",
        "password",
        "passwords",
        "phone",
        "phones",
        "pin",
        "secret",
        "secrets",
        "tax",
        "token",
        "tokens",
        "verifier",
    }
)
SAFE_NAMES = frozenset({"error_code", "status_code"})

_WORD = re.compile(r"[A-Z]?[a-z]+|[A-Z]+(?![a-z])|\d+")
_LABELLED = re.compile(
    r"(?i)\b((?:[a-z]+[_-])*(?:codes?|otp|pin|pass(?:word|code)|secret|tokens?|cookie))"
    r"((?:\s+(?:is|was|for|to))?[\"'\s:=()\[\]]{1,4})(?!\[redacted\])([^\s\"',;&()]+)"
)
_PATTERNS = (
    re.compile(r"(?i)\bbearer\s+[\w.~+/=-]+"),
    re.compile(r"\beyJ[\w-]+\.[\w-]+\.[\w-]*"),
    re.compile(r"(?<=://)[^/\s:@]+:[^/\s@]+(?=@)"),
    re.compile(r"(?i)\b[AP]\d{9}[A-Z]\b"),
    re.compile(r"(?<![\w.-])\+?(?:\d[ -]?){9,15}(?![\w-])"),
    re.compile(r"(?<![\w.-])\d{4,8}(?![\w-])"),
)


def is_sensitive_name(name: str) -> bool:
    if name.lower() in SAFE_NAMES:
        return False
    return any(word.lower() in SENSITIVE_WORDS for word in _WORD.findall(name))


def redact_text(value: str) -> str:
    value = _LABELLED.sub(lambda match: _redact_label(match), value)
    for pattern in _PATTERNS:
        value = pattern.sub(REDACTED, value)
    return value


def _redact_label(match: re.Match[str]) -> str:
    label, separator, _ = match.groups()
    if label.lower() in SAFE_NAMES:
        return match.group(0)
    return f"{label}{separator}{REDACTED}"


def redact(value: Any) -> Any:
    if value is None or isinstance(value, bool | float | int):
        return value
    if isinstance(value, Mapping):
        return {
            str(key): REDACTED if is_sensitive_name(str(key)) else redact(item)
            for key, item in value.items()
        }
    if isinstance(value, list | tuple | set | frozenset):
        return [redact(item) for item in value]
    return redact_text(str(value))
