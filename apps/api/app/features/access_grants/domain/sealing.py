from dataclasses import dataclass, field
from typing import Protocol

from app.features.access_grants.domain.errors import InvalidGrantError
from easylocker_rules import (
    ArmedGrant,
    CodeEntry,
    GrantTerms,
    InvalidRuleInputError,
    make_verifier,
)

CODE_DIGITS = 6


class CodeGenerator(Protocol):
    def new_code(self) -> str:
        """Six digits from a cryptographic random source, leading zeros kept."""


@dataclass(frozen=True)
class ServerKey:
    """The id is stored with each grant, so that a key change never makes a right code wrong."""

    id: str
    secret: bytes = field(repr=False)


@dataclass(frozen=True)
class CodeSealer:
    """Turns a fresh code into the verifier record the server keeps."""

    key: ServerKey
    codes: CodeGenerator = field(repr=False)

    def seal(self, terms: GrantTerms, phone_suffix: str | None) -> tuple[CodeEntry, ArmedGrant]:
        try:
            entry = CodeEntry(self.codes.new_code(), phone_suffix)
            if len(entry.code) == CODE_DIGITS:
                return entry, ArmedGrant(terms, make_verifier(self.key.secret, terms, entry))
        except InvalidRuleInputError:
            raise InvalidGrantError("the code, suffix or key is malformed") from None
        raise InvalidGrantError("the code has the wrong length")
