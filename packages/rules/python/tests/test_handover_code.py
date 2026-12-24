from concurrent.futures import ThreadPoolExecutor
from typing import Any

import pytest

from easylocker_rules import (
    ArmedGrant,
    CodeEntry,
    GrantTerms,
    GrantUse,
    HandoverCodeChecker,
    InvalidRuleInputError,
    KeypadLimit,
    VerifierState,
    make_verifier,
    verify_handover_code,
)

KEY = bytes(range(32))
TERMS = GrantTerms("3f2b8c1e-5d47-4a90-8b6e-0c1d2e3f4a5b", 1_000, 9_000, 5)
RIGHT = CodeEntry("482915", "5678")
WRONG = CodeEntry("000000", "5678")
GRANT = ArmedGrant(TERMS, make_verifier(KEY, TERMS, RIGHT))


class MemoryStore:
    def __init__(self) -> None:
        self.state: VerifierState | None = None

    def load(self) -> VerifierState | None:
        return self.state

    def save(self, state: VerifierState) -> None:
        self.state = state


class BrokenStore(MemoryStore):
    def save(self, state: VerifierState) -> None:
        raise OSError("disk full")


def _checker(store: MemoryStore) -> HandoverCodeChecker:
    return HandoverCodeChecker(KEY, store, lambda: 2_000, KeypadLimit(3, 60_000))


@pytest.mark.parametrize("bad", [float("nan"), float("inf"), 2_000.5, True, None])
def test_numbers_that_json_cannot_carry_are_refused(bad: Any) -> None:
    with pytest.raises(InvalidRuleInputError):
        verify_handover_code(KEY, GRANT, RIGHT, VerifierState(), bad)
    with pytest.raises(InvalidRuleInputError):
        GrantTerms(TERMS.grant_id, 1_000, bad, 5)
    with pytest.raises(InvalidRuleInputError):
        GrantUse(failed_attempts=bad)


def test_a_whole_float_gives_the_same_verifier_as_an_integer() -> None:
    same = GrantTerms(TERMS.grant_id, 1_000.0, 9_000.0, 5.0)  # type: ignore[arg-type]
    assert make_verifier(KEY, same, RIGHT) == GRANT.verifier


def test_codes_and_verifiers_do_not_appear_in_repr() -> None:
    shown = repr((RIGHT, GRANT))
    assert all(secret not in shown for secret in ("482915", "5678", GRANT.verifier))


def test_parallel_guesses_are_all_counted() -> None:
    store = MemoryStore()
    checker = _checker(store)
    with ThreadPoolExecutor(8) as pool:
        outcomes = list(pool.map(lambda _: checker.check(GRANT, WRONG).outcome, range(20)))
    assert outcomes.count("WRONG_CODE") == TERMS.attempt_limit
    assert outcomes.count("LOCKED") == 20 - TERMS.attempt_limit


def test_a_code_is_accepted_once_across_restarts() -> None:
    store = MemoryStore()
    assert _checker(store).check_keypad([GRANT], RIGHT).outcome == "ACCEPTED"
    assert _checker(store).check(GRANT, RIGHT).outcome == "ALREADY_USED"


def test_no_outcome_is_given_when_the_state_cannot_be_saved() -> None:
    with pytest.raises(OSError, match="disk full"):
        _checker(BrokenStore()).check(GRANT, RIGHT)
