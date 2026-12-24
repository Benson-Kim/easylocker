import re
from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType

from easylocker_rules.checks import require_string
from easylocker_rules.errors import InvalidRuleInputError
from easylocker_rules.text import clean_pasted

SUFFIX_DIGITS = 4

_SEPARATORS = re.compile(r"[ .()-]")
_INTERNATIONAL = re.compile(r"(?:\+|00)([0-9]+)")
_LOCAL = re.compile(r"[0-9]+")
_E164 = re.compile(r"\+[1-9][0-9]{7,14}")


@dataclass(frozen=True)
class PhoneCountry:
    calling_code: str
    trunk_prefix: str
    mobile: re.Pattern[str]

    def from_national(self, digits: str) -> str | None:
        national = digits.removeprefix(self.trunk_prefix)
        return f"+{self.calling_code}{national}" if self.mobile.fullmatch(national) else None

    def from_international(self, digits: str) -> str | None:
        if not digits.startswith(self.calling_code):
            return None
        return self.from_national(digits.removeprefix(self.calling_code))


PHONE_COUNTRIES: Mapping[str, PhoneCountry] = MappingProxyType(
    {
        "KE": PhoneCountry("254", "0", re.compile(r"[17][0-9]{8}")),
        "RO": PhoneCountry("40", "0", re.compile(r"7[0-9]{8}")),
    }
)


def normalise_phone(text: str, default_country: str) -> str | None:
    require_string(text)
    home = PHONE_COUNTRIES.get(default_country)
    if home is None:
        raise InvalidRuleInputError("no phone rule is registered for this country")
    compact = _SEPARATORS.sub("", clean_pasted(text))
    international = _INTERNATIONAL.fullmatch(compact)
    if international:
        candidates = (
            country.from_international(international.group(1))
            for country in PHONE_COUNTRIES.values()
        )
        return next((number for number in candidates if number), None)
    if not _LOCAL.fullmatch(compact):
        return None
    return home.from_national(compact) or home.from_international(compact)


def phone_suffix(e164: str) -> str:
    require_string(e164)
    if not _E164.fullmatch(e164):
        raise InvalidRuleInputError("the phone number is not in E.164 form")
    return e164[-SUFFIX_DIGITS:]
