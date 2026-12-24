from collections.abc import Iterable
from datetime import datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from sqlalchemy import (
    CHAR,
    CheckConstraint,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Numeric,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.features.pricing.domain.rate_card import CardStatus, RateCard
from app.features.pricing.domain.rates import (
    CardKind,
    LegKind,
    Rate,
    RateRule,
    RuleTerms,
    Service,
)
from app.shared.database import APPEND_ONLY, Base, Created, Identified, Updated, one_of
from app.shared.money import Money
from app.shared.tenancy import Guarded, OrganisationOwned
from app.shared.versioning import Versioned


class RateCardRow(Identified, Versioned, OrganisationOwned, Updated, Base):
    __tablename__ = "rate_card"
    __table_args__ = (
        one_of("kind", *(kind.value for kind in CardKind), name="kind"),
        one_of("status", *(status.value for status in CardStatus), name="status"),
        CheckConstraint("effective_to >= effective_from", name="dates"),
        CheckConstraint("status <> 'published' OR effective_from IS NOT NULL", name="published"),
        UniqueConstraint("id", "organisation_id"),
        Index(
            "uq_rate_card_organisation_id_kind",
            "organisation_id",
            "kind",
            unique=True,
            postgresql_where=text("status = 'published' AND effective_to IS NULL"),
        ),
        Index(None, "organisation_id", "created_at", "id"),
        Index(None, "status", "created_at", "id"),
    )

    organisation_id: Mapped[UUID] = mapped_column(ForeignKey("organisation.id"))
    kind: Mapped[str] = mapped_column(Text)
    name: Mapped[str] = mapped_column(Text)
    currency: Mapped[str] = mapped_column(CHAR(3))
    rules_version: Mapped[int]
    status: Mapped[str] = mapped_column(Text)
    effective_from: Mapped[datetime | None]
    effective_to: Mapped[datetime | None]


class RateRuleRow(Identified, Guarded, Created, Base):
    """Only the rules with the card's current rules_version count."""

    __tablename__ = "rate_rule"
    __table_args__ = (
        one_of("leg_kind", *(kind.value for kind in LegKind), name="leg_kind"),
        one_of("service", *(service.value for service in Service), name="service"),
        CheckConstraint("weight_from_g >= 0 AND weight_to_g > weight_from_g", name="weight_band"),
        CheckConstraint("price >= 0", name="price"),
        ForeignKeyConstraint(
            ["rate_card_id", "payee_organisation_id"], ["rate_card.id", "rate_card.organisation_id"]
        ),
        Index(None, "rate_card_id", "rules_version"),
        {"info": {APPEND_ONLY: True}},
    )

    rate_card_id: Mapped[UUID]
    rules_version: Mapped[int]
    leg_kind: Mapped[str] = mapped_column(Text)
    service: Mapped[str] = mapped_column(Text)
    zone_from: Mapped[str | None] = mapped_column(Text)
    zone_from_key: Mapped[str | None] = mapped_column(Text)
    zone_to: Mapped[str | None] = mapped_column(Text)
    zone_to_key: Mapped[str | None] = mapped_column(Text)
    weight_from_g: Mapped[int]
    weight_to_g: Mapped[int]
    price: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    payee_organisation_id: Mapped[UUID]


def changing_columns(card: RateCard) -> dict[str, Any]:
    return {
        "name": card.name,
        "rules_version": card.rules_version,
        "status": card.status.value,
        "effective_from": card.effective_from,
        "effective_to": card.effective_to,
        "updated_at": card.updated_at,
    }


def to_rule_row(card: RateCard, rule: RateRule) -> RateRuleRow:
    terms = rule.terms
    zone_from_key, zone_to_key = terms.zones
    return RateRuleRow(
        id=rule.id,
        rate_card_id=card.id,
        rules_version=card.rules_version,
        leg_kind=terms.leg_kind.value,
        service=terms.service.value,
        zone_from=terms.zone_from,
        zone_from_key=zone_from_key,
        zone_to=terms.zone_to,
        zone_to_key=zone_to_key,
        weight_from_g=terms.weight_from_g,
        weight_to_g=terms.weight_to_g,
        price=terms.price.amount,
        payee_organisation_id=card.organisation_id,
        created_at=card.updated_at,
    )


def to_terms(row: RateRuleRow, currency: str) -> RuleTerms:
    return RuleTerms(
        leg_kind=LegKind(row.leg_kind),
        service=Service(row.service),
        weight_from_g=row.weight_from_g,
        weight_to_g=row.weight_to_g,
        price=Money(row.price, currency),
        zone_from=row.zone_from,
        zone_to=row.zone_to,
    )


def to_card(row: RateCardRow, rules: Iterable[RateRuleRow]) -> RateCard:
    return RateCard(
        id=row.id,
        organisation_id=row.organisation_id,
        kind=CardKind(row.kind),
        name=row.name,
        currency=row.currency,
        rules=tuple(RateRule(rule.id, to_terms(rule, row.currency)) for rule in rules),
        rules_version=row.rules_version,
        status=CardStatus(row.status),
        effective_from=row.effective_from,
        effective_to=row.effective_to,
        version=row.version,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


def to_rate(row: RateRuleRow, currency: str) -> Rate:
    return Rate(
        rule_id=row.id,
        rules_version=row.rules_version,
        card_id=row.rate_card_id,
        payee_organisation_id=row.payee_organisation_id,
        terms=to_terms(row, currency),
    )
