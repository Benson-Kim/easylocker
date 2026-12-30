from datetime import datetime, timedelta
from typing import Protocol
from uuid import UUID

from app.features.terms.domain.terms import Acceptance, Terms


class TermsStore(Protocol):
    def add(self, terms: Terms) -> None:
        """Raises Conflict with draft_exists while another one waits."""

    def find_locked(self, terms_id: UUID) -> Terms | None: ...

    def save(self, terms: Terms, expected_version: int) -> None: ...

    def next_number(self) -> int:
        """Nobody else publishes until the transaction ends."""

    def coming(self, now: datetime) -> bool:
        """Whether published terms wait for their start."""

    def in_force(self, now: datetime) -> UUID | None: ...

    def accept(self, acceptance: Acceptance) -> bool:
        """False when this seller has agreed to them already."""


class Sellers(Protocol):
    def is_seller(self, organisation_id: UUID) -> bool: ...


class TermsRules(Protocol):
    def notice(self, now: datetime) -> timedelta: ...

    def fresh_for(self, now: datetime) -> timedelta: ...
