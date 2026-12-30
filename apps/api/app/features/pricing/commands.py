from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from app.features.pricing.domain.rate_card import RateCard
from app.features.pricing.domain.rates import CardKind, RuleTerms
from app.features.pricing.policy import PricingPolicy
from app.features.pricing.ports import PricingCurrency, RateCards
from app.shared.errors import Conflict, NotFound
from app.shared.ports import AuditRecord, AuditTrail, Subject
from app.shared.request_context import RequestContext
from app.shared.scope import Scope


@dataclass(frozen=True)
class DraftRateCard:
    kind: CardKind
    name: str
    currency: str
    rules: Sequence[RuleTerms]
    organisation_id: UUID | None = None


@dataclass(frozen=True)
class RewriteRateCard:
    card_id: UUID
    version: int
    name: str
    rules: Sequence[RuleTerms]


@dataclass(frozen=True)
class PublishRateCard:
    card_id: UUID
    version: int
    start: datetime | None = None


@dataclass(frozen=True)
class RetireRateCard:
    card_id: UUID
    version: int


class RateCardCommands:
    def __init__(
        self,
        context: RequestContext,
        cards: RateCards,
        currency: PricingCurrency,
        audit: AuditTrail,
        policy: PricingPolicy,
    ) -> None:
        self._context = context
        self._cards = cards
        self._currency = currency
        self._audit = audit
        self._policy = policy

    def permit_draft(self, kind: CardKind, organisation_id: UUID | None) -> None:
        self._policy.owner_for(self._context.actor, kind, organisation_id)

    def permit(self, card_id: UUID) -> None:
        scope = self._policy.manage(self._context.actor)
        self._permitted(self._cards.find(scope, card_id))

    def draft(self, command: DraftRateCard) -> RateCard:
        actor = self._context.actor
        owner = self._policy.owner_for(actor, command.kind, command.organisation_id)
        card = RateCard.draft(
            owner,
            command.kind,
            command.name,
            command.currency,
            command.rules,
            self._context.now(),
        )
        self._cards.add(card)
        self._record("rate_card.drafted", card)
        return card

    def rewrite(self, command: RewriteRateCard) -> RateCard:
        scope, card = self._load(command.card_id, command.version)
        card.rewrite(command.name, command.rules, self._context.now())
        return self._saved(scope, card, command.version, "rate_card.rewritten")

    def publish(self, command: PublishRateCard) -> RateCard:
        """The card in force until now ends where this one starts, in the same transaction."""
        scope, card = self._load(command.card_id, command.version)
        now = self._context.now()
        start = command.start or now
        used = self._currency.at(now)
        if card.currency != used:
            raise Conflict(f"Parcels are priced in {used}.", code="currency_not_used")
        card.publish(command.start, now)
        for earlier in self._cards.published_after(card.organisation_id, card.kind, start):
            before = earlier.version
            earlier.give_way(start, now)
            self._saved(scope, earlier, before, "rate_card.superseded")
        return self._saved(scope, card, command.version, "rate_card.published")

    def retire(self, command: RetireRateCard) -> RateCard:
        scope, card = self._load(command.card_id, command.version)
        card.retire(self._context.now())
        return self._saved(scope, card, command.version, "rate_card.retired")

    def _load(self, card_id: UUID, version: int) -> tuple[Scope, RateCard]:
        scope = self._policy.manage(self._context.actor)
        card = self._permitted(self._cards.find_locked(scope, card_id))
        card.require_version(version)
        return scope, card

    def _permitted(self, card: RateCard | None) -> RateCard:
        if card is None:
            raise NotFound("Rate card not found.")
        self._policy.manage_kind(self._context.actor, card.kind)
        return card

    def _saved(self, scope: Scope, card: RateCard, before: int, action: str) -> RateCard:
        self._cards.save(scope, card, before)
        self._record(action, card)
        return card

    def _record(self, action: str, card: RateCard) -> None:
        subject = Subject("rate_card", card.id)
        self._audit.record(AuditRecord(action, subject, card.snapshot(), version=card.version))
