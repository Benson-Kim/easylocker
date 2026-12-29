"""One call to the menu of a basic phone. The network can lose, repeat and reorder its steps, so
what was shown and what was done are kept here and not on the phone."""

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any
from uuid import UUID, uuid4

LASTS = timedelta(minutes=5)
"""Longer than any network keeps one open."""
BETWEEN = "*"


class AlreadyDoneError(Exception):
    """A programming error: a second effect in one session."""


@dataclass
class MenuSession:
    """`heard` is everything typed so far, as the gateway repeats it with each step. `answer` is
    the screen it got for that. `place` says which question is open, and is None once the session
    has ended."""

    id: UUID
    provider: str
    reference: str
    phone: str = field(repr=False)
    language: str
    heard: str = field(repr=False)
    created_at: datetime
    updated_at: datetime
    expires_at: datetime
    place: str | None = None
    facts: Mapping[str, Any] = field(default_factory=dict, repr=False)
    answer: str | None = field(default=None, repr=False)
    committed: bool = False
    steps: int = 0

    @classmethod
    def open(
        cls, provider: str, reference: str, phone: str, language: str, text: str, now: datetime
    ) -> "MenuSession":
        """What is typed behind the short code is dropped. A web page can dial for somebody, and
        would otherwise choose for them."""
        return cls(uuid4(), provider, reference, phone, language, text, now, now, now + LASTS)

    @property
    def has_ended(self) -> bool:
        return self.answer is not None and self.place is None

    def is_over(self, now: datetime) -> bool:
        return now >= self.expires_at

    def typed(self, text: str) -> str | None:
        """What is new in `text`. None for a repeat, for a step that comes late, and when steps
        are missing in between: then nobody has seen the question that this would answer."""
        if self.answer is None or self.has_ended:
            return None
        before = f"{self.heard}{BETWEEN}" if self.heard else ""
        if text == self.heard or not text.startswith(before):
            return None
        new = text[len(before) :]
        if BETWEEN in new:
            self.heard = text
            return None
        return new

    def show(
        self,
        answer: str,
        place: str | None,
        now: datetime,
        *,
        text: str,
        facts: Mapping[str, Any] | None = None,
    ) -> None:
        self.answer, self.place, self.facts = answer, place, dict(facts or {})
        self.heard, self.updated_at = text, now
        self.steps += 1

    def commit(self) -> None:
        """Before the one effect that a session may have, in its transaction."""
        if self.committed:
            raise AlreadyDoneError
        self.committed = True
