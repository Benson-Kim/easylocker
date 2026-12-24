import hashlib
import hmac
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field, replace
from types import MappingProxyType
from typing import Literal

from easylocker_rules.checks import require_flag, require_integer, require_string
from easylocker_rules.errors import InvalidRuleInputError

VerifyOutcome = Literal[
    "ACCEPTED", "WRONG_CODE", "ALREADY_USED", "LOCKED", "NOT_YET_VALID", "EXPIRED"
]
KeypadOutcome = Literal["ACCEPTED", "WRONG_CODE", "KEYPAD_LOCKED"]

MIN_KEY_BYTES = 32
MAX_ATTEMPT_LIMIT = 10

_DOMAIN = "easylocker/handover-code/v2"
_CODE = re.compile(r"[0-9]{4,10}")
_SUFFIX = re.compile(r"[0-9]{4}")
_GRANT_ID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
_VERIFIER = re.compile(r"[0-9a-f]{64}")


@dataclass(frozen=True)
class GrantTerms:
    grant_id: str
    not_before_ms: int
    expires_at_ms: int
    attempt_limit: int

    def __post_init__(self) -> None:
        require_string(self.grant_id)
        if not _GRANT_ID.fullmatch(self.grant_id):
            raise InvalidRuleInputError("malformed grant id")
        require_integer(self.not_before_ms)
        require_integer(self.expires_at_ms, minimum=self.not_before_ms + 1)
        require_integer(self.attempt_limit, minimum=1, maximum=MAX_ATTEMPT_LIMIT)


@dataclass(frozen=True)
class ArmedGrant:
    terms: GrantTerms
    verifier: str = field(repr=False)

    def __post_init__(self) -> None:
        require_string(self.verifier)
        if not _VERIFIER.fullmatch(self.verifier):
            raise InvalidRuleInputError("malformed verifier")


@dataclass(frozen=True)
class CodeEntry:
    code: str = field(repr=False)
    phone_suffix: str | None = field(repr=False)

    def __post_init__(self) -> None:
        require_string(self.code)
        if self.phone_suffix is not None:
            require_string(self.phone_suffix)

    def is_well_formed(self) -> bool:
        return bool(_CODE.fullmatch(self.code)) and (
            self.phone_suffix is None or bool(_SUFFIX.fullmatch(self.phone_suffix))
        )


@dataclass(frozen=True)
class GrantUse:
    failed_attempts: int = 0
    used: bool = False

    def __post_init__(self) -> None:
        require_integer(self.failed_attempts)
        require_flag(self.used)

    def refusal(self, terms: GrantTerms, now_ms: int) -> VerifyOutcome | None:
        if self.used:
            return "ALREADY_USED"
        if self.failed_attempts >= terms.attempt_limit:
            return "LOCKED"
        if now_ms < terms.not_before_ms:
            return "NOT_YET_VALID"
        if now_ms >= terms.expires_at_ms:
            return "EXPIRED"
        return None


@dataclass(frozen=True)
class KeypadLimit:
    max_misses: int
    lockout_ms: int

    def __post_init__(self) -> None:
        require_integer(self.max_misses, minimum=1)
        require_integer(self.lockout_ms, minimum=1)


@dataclass(frozen=True)
class VerifierState:
    """Everything one device remembers about codes. `uses` is keyed by grant id."""

    last_seen_ms: int = 0
    keypad_misses: int = 0
    keypad_locked_until_ms: int = 0
    uses: Mapping[str, GrantUse] = field(default_factory=lambda: MappingProxyType({}))

    def __post_init__(self) -> None:
        require_integer(self.last_seen_ms)
        require_integer(self.keypad_misses)
        require_integer(self.keypad_locked_until_ms)

    def seen_at(self, now_ms: int) -> "VerifierState":
        require_integer(now_ms)
        return replace(self, last_seen_ms=max(now_ms, self.last_seen_ms))

    def use_of(self, grant_id: str) -> GrantUse:
        return self.uses.get(grant_id, GrantUse())

    def with_use(self, grant_id: str, use: GrantUse) -> "VerifierState":
        return replace(self, uses=MappingProxyType({**self.uses, grant_id: use}))

    def with_acceptance(self, grant_id: str) -> "VerifierState":
        return self.with_use(grant_id, replace(self.use_of(grant_id), used=True))

    def with_failed_attempt(self, grant_id: str) -> "VerifierState":
        use = self.use_of(grant_id)
        return self.with_use(grant_id, replace(use, failed_attempts=use.failed_attempts + 1))

    def with_keypad_miss(self, limit: KeypadLimit) -> "VerifierState":
        misses = self.keypad_misses + 1
        if misses < limit.max_misses:
            return replace(self, keypad_misses=misses)
        locked_until = self.last_seen_ms + limit.lockout_ms
        return replace(self, keypad_misses=0, keypad_locked_until_ms=locked_until)


@dataclass(frozen=True)
class Verification:
    outcome: VerifyOutcome
    state: VerifierState


@dataclass(frozen=True)
class KeypadVerification:
    outcome: KeypadOutcome
    grant_id: str | None
    state: VerifierState


def _require_key(device_key: bytes) -> None:
    if len(device_key) < MIN_KEY_BYTES:
        raise InvalidRuleInputError("the device key is too short")


def _mac(device_key: bytes, terms: GrantTerms, entry: CodeEntry) -> str:
    lines = (
        _DOMAIN,
        terms.grant_id,
        str(int(terms.not_before_ms)),
        str(int(terms.expires_at_ms)),
        str(int(terms.attempt_limit)),
        entry.phone_suffix or "",
        entry.code,
    )
    return hmac.new(device_key, "\n".join(lines).encode("ascii"), hashlib.sha256).hexdigest()


def _matches(device_key: bytes, grant: ArmedGrant, entry: CodeEntry) -> bool:
    return entry.is_well_formed() and hmac.compare_digest(
        _mac(device_key, grant.terms, entry), grant.verifier
    )


def make_verifier(device_key: bytes, terms: GrantTerms, entry: CodeEntry) -> str:
    _require_key(device_key)
    if not entry.is_well_formed():
        raise InvalidRuleInputError("malformed code or phone suffix")
    return _mac(device_key, terms, entry)


def verify_handover_code(
    device_key: bytes, grant: ArmedGrant, entry: CodeEntry, state: VerifierState, now_ms: int
) -> Verification:
    """Check an entry for a parcel already identified, for example by scanning its label.

    Persist the returned state durably before showing the outcome or opening a door.
    """
    _require_key(device_key)
    seen = state.seen_at(now_ms)
    grant_id = grant.terms.grant_id
    refusal = seen.use_of(grant_id).refusal(grant.terms, seen.last_seen_ms)
    if refusal is not None:
        return Verification(refusal, seen)
    if _matches(device_key, grant, entry):
        return Verification("ACCEPTED", seen.with_acceptance(grant_id))
    return Verification("WRONG_CODE", seen.with_failed_attempt(grant_id))


def verify_keypad_entry(
    device_key: bytes,
    grants: Sequence[ArmedGrant],
    entry: CodeEntry,
    state: VerifierState,
    now_ms: int,
    limit: KeypadLimit,
) -> KeypadVerification:
    """Find which armed grant an entry opens when nothing says which parcel it is for.

    A miss counts against the keypad and never against a grant. Persist the returned state
    durably before showing the outcome or opening a door.
    """
    _require_key(device_key)
    if len({grant.terms.grant_id for grant in grants}) != len(grants):
        raise InvalidRuleInputError("a grant is listed twice")
    seen = state.seen_at(now_ms)
    if seen.last_seen_ms < seen.keypad_locked_until_ms:
        return KeypadVerification("KEYPAD_LOCKED", None, seen)
    matching = [
        grant.terms.grant_id
        for grant in grants
        if seen.use_of(grant.terms.grant_id).refusal(grant.terms, seen.last_seen_ms) is None
        and _matches(device_key, grant, entry)
    ]
    if not matching:
        return KeypadVerification("WRONG_CODE", None, seen.with_keypad_miss(limit))
    accepted = replace(seen.with_acceptance(matching[0]), keypad_misses=0)
    return KeypadVerification("ACCEPTED", matching[0], accepted)
