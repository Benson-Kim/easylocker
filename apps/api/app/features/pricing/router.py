from datetime import datetime
from decimal import Decimal
from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field

from app.features.pricing.commands import (
    DraftRateCard,
    PublishRateCard,
    RetireRateCard,
    RewriteRateCard,
)
from app.features.pricing.domain.quoting import DestinationKind, NotOffered
from app.features.pricing.domain.rate_card import CardStatus
from app.features.pricing.domain.rates import (
    HEAVIEST_G,
    MOST_RULES,
    CardKind,
    LegKind,
    RuleTerms,
    Service,
)
from app.features.pricing.queries import QuoteRequest, RateCardFilter
from app.features.pricing.wiring import parcel_quotes, rate_card_commands, rate_card_queries
from app.shared.access import Permission
from app.shared.errors import ValidationFailed
from app.shared.http.access import requires
from app.shared.http.dependencies import Paging, RequestModel
from app.shared.http.parcel_size import FitsParcel, Size
from app.shared.http.reads import SignedInReads
from app.shared.http.views import ReadView
from app.shared.http.writes import Latest, SignedInWrites
from app.shared.money import Money
from app.shared.ports import Subject
from app.shared.request_context import Actor
from app.shared.uow import UnitOfWork

router = APIRouter(tags=["pricing"])

Version = Annotated[int, Field(ge=1, le=2_147_483_646, strict=True)]
Name = Annotated[str, Field(min_length=1, max_length=200)]
Zone = Annotated[str, Field(min_length=1, max_length=200)]
Weight = Annotated[int, Field(ge=0, le=HEAVIEST_G, strict=True)]
Amount = Annotated[Decimal, Field(ge=0, max_digits=12, decimal_places=2)]
Currency = Annotated[str, Field(pattern=r"^[A-Z]{3}$")]
Area = Annotated[str, Query(min_length=1, max_length=200)]


class NewRule(RequestModel):
    """Prices parcels over weight_from_g and up to weight_to_g. A zone left out is any zone."""

    leg_kind: LegKind
    service: Service
    weight_from_g: Weight
    weight_to_g: Weight
    price: Amount
    zone_from: Zone | None = None
    zone_to: Zone | None = None

    def terms(self, currency: str) -> RuleTerms:
        return RuleTerms(
            leg_kind=self.leg_kind,
            service=self.service,
            weight_from_g=self.weight_from_g,
            weight_to_g=self.weight_to_g,
            price=Money(self.price, currency),
            zone_from=self.zone_from,
            zone_to=self.zone_to,
        )


Rules = Annotated[list[NewRule], Field(max_length=MOST_RULES)]


class NewRateCard(RequestModel):
    """organisation_id is for staff who keep the card for a carrier, a rider group or a host."""

    kind: CardKind = CardKind.PARTY
    name: Name
    currency: Currency
    rules: Rules
    organisation_id: UUID | None = None


class RateCardReplacement(RequestModel):
    version: Version
    name: Name
    rules: Rules


class Publication(RequestModel):
    """Without effective_from the card takes effect at once."""

    version: Version
    effective_from: AwareDatetime | None = None


class RateCardVersion(RequestModel):
    version: Version


class PriceItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    amount: Decimal
    currency: str


class RuleTermsItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    leg_kind: LegKind
    service: Service
    zone_from: str | None
    zone_to: str | None
    weight_from_g: int
    weight_to_g: int
    price: PriceItem


class RuleItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    terms: RuleTermsItem


class RateCardItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    organisation_id: UUID
    kind: CardKind
    name: str
    currency: str
    status: CardStatus
    effective_from: datetime | None
    effective_to: datetime | None
    rules_version: int
    version: int
    created_at: datetime
    updated_at: datetime


class RateCardView(RateCardItem, ReadView):
    rules: list[RuleItem]


class RateCardPage(ReadView):
    model_config = ConfigDict(from_attributes=True)

    items: list[RateCardItem]
    next_cursor: str | None


class PublishedRateCardItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    organisation_id: UUID
    kind: CardKind
    name: str
    currency: str
    effective_from: datetime
    effective_to: datetime | None


class PublishedRateCardView(PublishedRateCardItem, ReadView):
    rules: list[RuleItem]


class PublishedRateCardPage(ReadView):
    model_config = ConfigDict(from_attributes=True)

    items: list[PublishedRateCardItem]
    next_cursor: str | None


class PriceLineItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    kind: str = Field(description="A leg kind of a rate rule, or point_handling.")
    from_area: str
    to_area: str
    amount: PriceItem
    payee_organisation_id: UUID
    rule_id: UUID
    rule_version: int


class CarrierItem(BaseModel):
    """Who carries the parcel, and under which courier licence. Show both."""

    model_config = ConfigDict(from_attributes=True)

    name: str
    licence_number: str


class QuotedOptionItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str = Field(description="Send it with the booking. The server prices the parcel again.")
    destination_kind: DestinationKind
    location_id: UUID | None
    service: Service
    total: PriceItem
    platform_fee: PriceItem
    lines: list[PriceLineItem]
    size: Size
    expires_at: datetime
    carriers: list[CarrierItem]


class MissingOptionItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    destination_kind: DestinationKind | None
    location_id: UUID | None
    service: Service | None
    reason: NotOffered


class LiabilityCap(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    amount: Decimal
    currency: str


class QuoteView(ReadView):
    model_config = ConfigDict(from_attributes=True)

    quote_id: UUID = Field(description="Send it with the option chosen. It books one parcel.")
    options: list[QuotedOptionItem]
    missing: list[MissingOptionItem]
    liability_cap: LiabilityCap = Field(
        description="The most we pay for one lost or damaged parcel. A booking made with this quote"
        " keeps it."
    )


def rate_card_filter(
    status: CardStatus | None = None, kind: CardKind | None = None
) -> RateCardFilter:
    return RateCardFilter(status, kind)


def quote_request(
    from_area: Area,
    size: FitsParcel,
    to_area: Annotated[str | None, Query(min_length=1, max_length=200)] = None,
    location_id: UUID | None = None,
) -> QuoteRequest:
    if size is None:
        raise ValidationFailed("Send all three sides and the weight.", code="incomplete_size")
    return QuoteRequest(from_area, size, to_area, location_id)


def as_stored(uow: UnitOfWork, card_id: UUID) -> Any:
    return rate_card_queries(uow.session).one(uow.context.actor, card_id)


def latest_card(actor: Actor, card_id: UUID) -> Latest:
    return Latest(
        Subject("rate_card", card_id),
        lambda session: rate_card_queries(session).one(actor, card_id),
    )


@router.get("/quotes", response_model=QuoteView, dependencies=[requires(Permission.PARCELS_BOOK)])
def read_quote(
    reads: SignedInReads, wanted: Annotated[QuoteRequest, Depends(quote_request)]
) -> Any:
    actor, now = reads.context.actor, reads.context.now()
    return reads.run(
        lambda session: parcel_quotes(session, now).quote(actor, wanted), view=QuoteView
    )


@router.post(
    "/rate-cards",
    status_code=201,
    response_model=RateCardView,
    dependencies=[requires(Permission.RATE_CARDS_MANAGE)],
)
def draft_rate_card(sent: NewRateCard, writes: SignedInWrites) -> Any:
    command = DraftRateCard(
        kind=sent.kind,
        name=sent.name,
        currency=sent.currency,
        rules=[rule.terms(sent.currency) for rule in sent.rules],
        organisation_id=sent.organisation_id,
    )
    return writes.run(
        lambda uow: as_stored(uow, rate_card_commands(uow).draft(command).id),
        permit=lambda uow: rate_card_commands(uow).permit_draft(sent.kind, sent.organisation_id),
        view=RateCardView,
        status_code=201,
    )


@router.get(
    "/rate-cards",
    response_model=RateCardPage,
    dependencies=[requires(Permission.RATE_CARDS_READ)],
)
def list_rate_cards(
    reads: SignedInReads,
    paging: Paging,
    wanted: Annotated[RateCardFilter, Depends(rate_card_filter)],
) -> Any:
    actor = reads.context.actor
    return reads.run(
        lambda session: rate_card_queries(session).page(actor, wanted, paging), view=RateCardPage
    )


@router.get(
    "/rate-cards/published",
    response_model=PublishedRateCardPage,
    dependencies=[requires(Permission.PARCELS_BOOK)],
)
def list_published_rate_cards(reads: SignedInReads, paging: Paging) -> Any:
    actor, now = reads.context.actor, reads.context.now()
    return reads.run(
        lambda session: rate_card_queries(session).published(actor, now, paging),
        view=PublishedRateCardPage,
    )


@router.get(
    "/rate-cards/published/{card_id}",
    response_model=PublishedRateCardView,
    dependencies=[requires(Permission.PARCELS_BOOK)],
)
def read_published_rate_card(card_id: UUID, reads: SignedInReads) -> Any:
    actor, now = reads.context.actor, reads.context.now()
    return reads.run(
        lambda session: rate_card_queries(session).published_one(actor, card_id, now),
        view=PublishedRateCardView,
    )


@router.get(
    "/rate-cards/{card_id}",
    response_model=RateCardView,
    dependencies=[requires(Permission.RATE_CARDS_READ)],
)
def read_rate_card(card_id: UUID, reads: SignedInReads) -> Any:
    actor = reads.context.actor
    return reads.run(
        lambda session: rate_card_queries(session).one(actor, card_id), view=RateCardView
    )


@router.put(
    "/rate-cards/{card_id}",
    response_model=RateCardView,
    dependencies=[requires(Permission.RATE_CARDS_MANAGE)],
)
def rewrite_rate_card(card_id: UUID, sent: RateCardReplacement, writes: SignedInWrites) -> Any:
    actor = writes.context.actor

    def rewrite(uow: UnitOfWork) -> Any:
        currency = as_stored(uow, card_id).currency
        rules = [rule.terms(currency) for rule in sent.rules]
        command = RewriteRateCard(card_id, sent.version, sent.name, rules)
        return as_stored(uow, rate_card_commands(uow).rewrite(command).id)

    return writes.run(
        rewrite,
        permit=lambda uow: rate_card_commands(uow).permit(card_id),
        view=RateCardView,
        latest=latest_card(actor, card_id),
    )


@router.post(
    "/rate-cards/{card_id}/publish",
    response_model=RateCardView,
    dependencies=[requires(Permission.RATE_CARDS_MANAGE)],
)
def publish_rate_card(card_id: UUID, sent: Publication, writes: SignedInWrites) -> Any:
    command = PublishRateCard(card_id, sent.version, sent.effective_from)
    return writes.run(
        lambda uow: as_stored(uow, rate_card_commands(uow).publish(command).id),
        permit=lambda uow: rate_card_commands(uow).permit(card_id),
        view=RateCardView,
        latest=latest_card(writes.context.actor, card_id),
    )


@router.post(
    "/rate-cards/{card_id}/retire",
    response_model=RateCardView,
    dependencies=[requires(Permission.RATE_CARDS_MANAGE)],
)
def retire_rate_card(card_id: UUID, sent: RateCardVersion, writes: SignedInWrites) -> Any:
    command = RetireRateCard(card_id, sent.version)
    return writes.run(
        lambda uow: as_stored(uow, rate_card_commands(uow).retire(command).id),
        permit=lambda uow: rate_card_commands(uow).permit(card_id),
        view=RateCardView,
        latest=latest_card(writes.context.actor, card_id),
    )
