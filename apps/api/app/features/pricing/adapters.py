from collections.abc import Sequence
from datetime import datetime
from uuid import UUID

from psycopg.errors import ForeignKeyViolation, UniqueViolation
from sqlalchemy import ColumnElement, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.features.pricing.domain.rate_card import CardStatus, RateCard
from app.features.pricing.domain.rates import CardKind
from app.features.pricing.tables import (
    RateCardRow,
    RateRuleRow,
    changing_columns,
    to_card,
    to_rule_row,
)
from app.features.settings.queries import PRICING_CURRENCY, SqlSettingValues
from app.shared.errors import Conflict, NotFound
from app.shared.scope import Scope
from app.shared.tenancy import within
from app.shared.versioning import update_versioned


class SqlRateCards:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, card: RateCard) -> None:
        self._session.add(
            RateCardRow(
                id=card.id,
                organisation_id=card.organisation_id,
                kind=card.kind.value,
                currency=card.currency,
                version=card.version,
                created_at=card.created_at,
                **changing_columns(card),
            )
        )
        try:
            self._session.flush()
        except IntegrityError as error:
            if isinstance(error.orig, ForeignKeyViolation):
                raise NotFound("Organisation not found.") from None
            raise
        self._add_rules(card)

    def find(self, scope: Scope, card_id: UUID) -> RateCard | None:
        return next(iter(self._load(scope, RateCardRow.id == card_id, locked=False)), None)

    def find_locked(self, scope: Scope, card_id: UUID) -> RateCard | None:
        return next(iter(self._load(scope, RateCardRow.id == card_id, locked=True)), None)

    def published_after(
        self, organisation_id: UUID, kind: CardKind, moment: datetime
    ) -> Sequence[RateCard]:
        return self._load(
            Scope.organisation(organisation_id),
            RateCardRow.kind == kind.value,
            RateCardRow.status == CardStatus.PUBLISHED.value,
            or_(RateCardRow.effective_to.is_(None), RateCardRow.effective_to > moment),
            locked=True,
        )

    def save(self, scope: Scope, card: RateCard, expected_version: int) -> None:
        try:
            update_versioned(
                self._session,
                RateCardRow,
                card.id,
                reach=scope,
                expected_version=expected_version,
                new_version=card.version,
                values=changing_columns(card),
            )
        except IntegrityError as error:
            if isinstance(error.orig, UniqueViolation):
                raise Conflict(
                    "Another rate card was just published. Look at it first.",
                    code="later_rate_card_planned",
                ) from None
            raise
        self._add_rules(card)

    def _add_rules(self, card: RateCard) -> None:
        """Only a set that is not stored yet. Stored rules never change."""
        stored = self._session.scalar(
            within(
                select(RateRuleRow.id),
                RateRuleRow,
                RateRuleRow.rate_card_id == card.id,
            )
            .where(RateRuleRow.rules_version == card.rules_version)
            .limit(1)
        )
        if stored is None:
            self._session.add_all(to_rule_row(card, rule) for rule in card.rules)
            self._session.flush()

    def _load(self, scope: Scope, *conditions: ColumnElement[bool], locked: bool) -> list[RateCard]:
        statement = (
            within(select(RateCardRow).where(*conditions), RateCardRow, scope)
            .order_by(RateCardRow.id)
            .execution_options(populate_existing=True)
        )
        if locked:
            statement = statement.with_for_update()
        return [to_card(row, self._rules(row)) for row in self._session.scalars(statement).all()]

    def _rules(self, card: RateCardRow) -> Sequence[RateRuleRow]:
        statement = within(select(RateRuleRow), RateRuleRow, RateRuleRow.rate_card_id == card.id)
        return self._session.scalars(
            statement.where(RateRuleRow.rules_version == card.rules_version).order_by(
                RateRuleRow.id
            )
        ).all()


class CurrencyFromSettings:
    def __init__(self, values: SqlSettingValues) -> None:
        self._values = values

    def at(self, now: datetime) -> str:
        return self._values.value(PRICING_CURRENCY, now)
