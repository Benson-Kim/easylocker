import re
from collections.abc import Mapping
from typing import Any

from app.shared.secret import Secret

SENSITIVE_PARTS = (
    "accesskey",
    "apikey",
    "authorization",
    "connectionstring",
    "cookie",
    "credential",
    "databaseurl",
    "email",
    "encryptionkey",
    "fullname",
    "idnumber",
    "jwt",
    "krapin",
    "mobile",
    "msisdn",
    "nationalid",
    "otp",
    "passcode",
    "passphrase",
    "passport",
    "passwd",
    "password",
    "phone",
    "privatekey",
    "recipientname",
    "secret",
    "session",
    "signingkey",
    "taxid",
    "token",
    "verification",
    "verifier",
    "whatsapp",
)
SENSITIVE_WORDS = frozenset(
    {"address", "code", "codes", "dsn", "key", "pin", "pwd", "refresh", "tax", "tel"}
)
SAFE_NAMES = frozenset(
    {
        "barcode",
        "countrycode",
        "currencycode",
        "dedupekey",
        "errorcode",
        "exitcode",
        "languagecode",
        "locationcode",
        "objectkey",
        "organisationcode",
        "pluscode",
        "postcode",
        "reasoncode",
        "statuscode",
        "templatekey",
    }
)
MAX_NAME_LENGTH = 100
MAX_DEPTH = 8

_WORD = re.compile(r"[A-Z]?[a-z]+|[A-Z]+(?![a-z])|\d+")


class SensitiveValue(Exception):
    """A programming error: a secret or personal field was about to be stored in the clear."""


def is_sensitive_name(name: str) -> bool:
    name = name[:MAX_NAME_LENGTH]
    joined = re.sub(r"[\W_]", "", name).lower()
    if joined in SAFE_NAMES:
        return False
    if joined.endswith(("code", "codes")) or any(part in joined for part in SENSITIVE_PARTS):
        return True
    return any(word.lower() in SENSITIVE_WORDS for word in _WORD.findall(name))


def refuse_sensitive(value: Any, place: str, *, path: str = "", depth: int = 0) -> None:
    if depth > MAX_DEPTH:
        raise SensitiveValue(f"{place} is nested too deeply to check")
    if isinstance(value, Secret):
        raise SensitiveValue(f"{place} holds a secret at {path or 'the top'}")
    if isinstance(value, Mapping):
        for key, item in value.items():
            name = f"{path}.{key}" if path else str(key)
            if is_sensitive_name(str(key)):
                raise SensitiveValue(f"{place} has the sensitive field {name}")
            refuse_sensitive(item, place, path=name, depth=depth + 1)
    elif isinstance(value, list | tuple | set | frozenset):
        for item in value:
            refuse_sensitive(item, place, path=path, depth=depth + 1)
