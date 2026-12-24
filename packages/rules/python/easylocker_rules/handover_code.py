import hashlib
import hmac
import re
from dataclasses import dataclass, replace
from typing import Literal

from easylocker_rules.errors import InvalidRuleInputError

VerifyOutcome = Literal[
    "ACCEPTED", "WRONG_CODE", "ALREADY_USED", "LOCKED", "NOT_YET_VALID", "EXPIRED"
]

MIN_KEY_BYTES = 32

_DOMAIN = "easylocker/handover-code/v1"
_CODE = re.compile(r"[0-9]{4,10}")
_SUFFIX = re.compile(r"[0-9]{4}")
_GRANT_ID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
_VERIFIER = re.compile(r"[0-9a-f]{64}")


@dataclass(frozen=True)
class ArmedGrant:
    grant_id: str
    verifier: str
    not_before_ms: int
    expires_at_ms: int
    attempt_limit: int

    def __post_init__(self) -> None:
        if not _GRANT_ID.fullmatch(self.grant_id) or not _VERIFIER.fullmatch(self.verifier):
            raise InvalidRuleInputError("malformed grant")
        if self.attempt_limit < 1 or self.expires_at_ms <= self.not_before_ms:
            raise InvalidRuleInputError("malformed grant limits")


@dataclass(frozen=True)
class CodeEntry:
    code: str
    phone_suffix: str | None

    def is_well_formed(self) -> bool:
        return bool(_CODE.fullmatch(self.code)) and (
            self.phone_suffix is None or bool(_SUFFIX.fullmatch(self.phone_suffix))
        )


@dataclass(frozen=True)
class VerifierState:
    failed_attempts: int
    used_grant_ids: frozenset[str]


@dataclass(frozen=True)
class Verification:
    outcome: VerifyOutcome
    state: VerifierState


def _require_key(device_key: bytes) -> None:
    if len(device_key) < MIN_KEY_BYTES:
        raise InvalidRuleInputError("the device key is too short")


def _mac(device_key: bytes, grant_id: str, entry: CodeEntry) -> str:
    message = "\n".join((_DOMAIN, grant_id, entry.phone_suffix or "", entry.code))
    return hmac.new(device_key, message.encode("ascii"), hashlib.sha256).hexdigest()


def make_verifier(device_key: bytes, grant_id: str, entry: CodeEntry) -> str:
    _require_key(device_key)
    if not _GRANT_ID.fullmatch(grant_id) or not entry.is_well_formed():
        raise InvalidRuleInputError("malformed grant id, code or phone suffix")
    return _mac(device_key, grant_id, entry)


def _refusal(grant: ArmedGrant, state: VerifierState, now_ms: int) -> VerifyOutcome | None:
    if grant.grant_id in state.used_grant_ids:
        return "ALREADY_USED"
    if state.failed_attempts >= grant.attempt_limit:
        return "LOCKED"
    if now_ms < grant.not_before_ms:
        return "NOT_YET_VALID"
    if now_ms >= grant.expires_at_ms:
        return "EXPIRED"
    return None


def verify_handover_code(
    device_key: bytes, grant: ArmedGrant, entry: CodeEntry, state: VerifierState, now_ms: int
) -> Verification:
    """Persist the returned state durably before showing the outcome or opening a door."""
    _require_key(device_key)
    refusal = _refusal(grant, state, now_ms)
    if refusal is not None:
        return Verification(refusal, state)
    if entry.is_well_formed() and hmac.compare_digest(
        _mac(device_key, grant.grant_id, entry), grant.verifier
    ):
        used = state.used_grant_ids | {grant.grant_id}
        return Verification("ACCEPTED", replace(state, used_grant_ids=used))
    return Verification("WRONG_CODE", replace(state, failed_attempts=state.failed_attempts + 1))
