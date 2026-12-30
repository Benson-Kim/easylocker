from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Any
from uuid import UUID, uuid4

from app.features.pricing.domain.rates import CardKind, RateRule, RuleTerms, make_rules
from app.shared.errors import Conflict, StaleVersion, ValidationFailed
from app.shared.money import require_currency


class CardStatus(str, Enum):
    DRAFT = "draft"
    PUBLISHED = "published"
    RETIRED = "retired"


@dataclass
class RateCard:
    """What one organisation charges. Only a draft can be edited, so a price that was quoted can
    always be traced to the rule it came from. The payee of every rule is the organisation."""

    id: UUID
    organisation_id: UUID
    kind: CardKind
    name: str
    currency: str
    rules: tuple[RateRule, ...]
    rules_version: int
    status: CardStatus
    effective_from: datetime | None
    effective_to: datetime | None
    version: int
    created_at: datetime
    updated_at: datetime

    @classmethod
    def draft(
        cls,
        organisation_id: UUID,
        kind: CardKind,
        name: str,
        currency: str,
        rules: Sequence[RuleTerms],
        now: datetime,
    ) -> "RateCard":
        require_currency(currency)
        return cls(
            id=uuid4(),
            organisation_id=organisation_id,
            kind=kind,
            name=_named(name),
            currency=currency,
            rules=make_rules(kind, currency, rules),
            rules_version=1,
            status=CardStatus.DRAFT,
            effective_from=None,
            effective_to=None,
            version=1,
            created_at=now,
            updated_at=now,
        )

    def require_version(self, version: int) -> None:
        if version != self.version:
            raise StaleVersion

    def rewrite(self, name: str, rules: Sequence[RuleTerms], now: datetime) -> None:
        if self.status is not CardStatus.DRAFT:
            raise Conflict(
                "Only a draft can be edited. Make a new rate card instead.",
                code="rate_card_published",
            )
        self.name = _named(name)
        self.rules = make_rules(self.kind, self.currency, rules)
        self.rules_version += 1
        self._changed(now)

    def publish(self, start: datetime | None, now: datetime) -> None:
        """Without a start the card takes effect now."""
        if self.status is not CardStatus.DRAFT:
            raise Conflict("Only a draft can be published.", code="rate_card_published")
        if not self.rules:
            raise Conflict("The rate card has no rules.", code="rate_card_empty")
        if start is not None and start < now:
            raise ValidationFailed("A rate card cannot start in the past.", code="starts_in_past")
        self.status = CardStatus.PUBLISHED
        self.effective_from = start or now
        self._changed(now)

    def give_way(self, start: datetime, now: datetime) -> None:
        """Another card of the same organisation takes over at start."""
        if self.effective_from is None or self.effective_from >= start:
            raise Conflict(
                "A later rate card is already planned. Retire it first.",
                code="later_rate_card_planned",
            )
        self.effective_to = start
        self._changed(now)

    def retire(self, now: datetime) -> None:
        if self.status is CardStatus.RETIRED:
            raise Conflict("The rate card is retired already.", code="rate_card_retired")
        self.status = CardStatus.RETIRED
        if self.effective_from is not None and not self._ended_by(now):
            self.effective_to = max(self.effective_from, now)
        self._changed(now)

    def _ended_by(self, now: datetime) -> bool:
        return self.effective_to is not None and self.effective_to <= now

    def _changed(self, now: datetime) -> None:
        self.version += 1
        self.updated_at = now

    def snapshot(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "kind": self.kind.value,
            "status": self.status.value,
            "currency": self.currency,
            "rules_version": self.rules_version,
            "rule_count": len(self.rules),
            "effective_from": self.effective_from.isoformat() if self.effective_from else None,
            "effective_to": self.effective_to.isoformat() if self.effective_to else None,
        }


def _named(name: str) -> str:
    if not name.strip():
        raise ValidationFailed("A rate card needs a name.")
    return name.strip()
