"""What a company that carries calls to our short code has to be told apart by, and nothing more."""

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Protocol

from app.shared.secret import Secret


class UnreadableCall(Exception):
    """It does not say who calls, or which call it belongs to."""


@dataclass(frozen=True)
class Dialled:
    """One step of a call. `text` is everything typed in the call so far."""

    reference: str
    phone: Secret
    text: str = field(repr=False)


class Gateway(Protocol):
    name: str

    def read(self, sent: Mapping[str, str]) -> Dialled:
        """Raises UnreadableCall."""

    def answer(self, screen: str, *, goes_on: bool) -> str: ...
