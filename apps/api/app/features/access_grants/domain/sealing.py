from dataclasses import dataclass, field
from typing import Protocol

from app.features.access_grants.domain.errors import InvalidGrantError
from easylocker_rules import ArmedGrant, CodeEntry, GrantTerms, make_verifier

CODE_DIGITS = 6


class CodeGenerator(Protocol):
    def new_code(self) -> str:
        """Six digits from a cryptographic random source, leading zeros kept."""


@dataclass(frozen=True)
class CodeSealer:
    """Turns a fresh code into the verifier record the server keeps."""

    server_key: bytes = field(repr=False)
    codes: CodeGenerator = field(repr=False)

    def seal(self, terms: GrantTerms, phone_suffix: str | None) -> tuple[CodeEntry, ArmedGrant]:
        entry = CodeEntry(self.codes.new_code(), phone_suffix)
        if len(entry.code) != CODE_DIGITS or not entry.is_well_formed():
            raise InvalidGrantError("the code or the phone suffix is malformed")
        return entry, ArmedGrant(terms, make_verifier(self.server_key, terms, entry))
