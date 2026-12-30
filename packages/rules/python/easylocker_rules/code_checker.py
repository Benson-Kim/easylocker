from collections.abc import Callable, Sequence
from threading import Lock
from typing import Protocol

from easylocker_rules.handover_code import (
    ArmedGrant,
    CodeEntry,
    KeypadLimit,
    KeypadVerification,
    Verification,
    VerifierState,
    verify_handover_code,
    verify_keypad_entry,
)


class VerifierStateStore(Protocol):
    def load(self) -> VerifierState | None: ...

    def save(self, state: VerifierState) -> None:
        """Return only once the state would survive a power cut."""


class HandoverCodeChecker:
    """Owns the device's verifier state: one check at a time, saved before the outcome is known."""

    def __init__(
        self,
        device_key: bytes,
        store: VerifierStateStore,
        now_ms: Callable[[], int],
        keypad_limit: KeypadLimit,
    ) -> None:
        self._device_key = device_key
        self._store = store
        self._now_ms = now_ms
        self._keypad_limit = keypad_limit
        self._lock = Lock()

    def check(self, grant: ArmedGrant, entry: CodeEntry) -> Verification:
        with self._lock:
            result = verify_handover_code(
                self._device_key, grant, entry, self._load(), self._now_ms()
            )
            self._store.save(result.state)
            return result

    def check_keypad(self, grants: Sequence[ArmedGrant], entry: CodeEntry) -> KeypadVerification:
        with self._lock:
            result = verify_keypad_entry(
                self._device_key,
                grants,
                entry,
                self._load(),
                self._now_ms(),
                self._keypad_limit,
            )
            self._store.save(result.state)
            return result

    def _load(self) -> VerifierState:
        return self._store.load() or VerifierState()
