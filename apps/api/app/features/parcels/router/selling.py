"""What a seller sets up before booking, and what operations lets them do."""

from datetime import datetime
from decimal import Decimal
from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict, Field

from app.features.parcels.commands.collection_address import SetCollectionAddress
from app.features.parcels.commands.seller_limits import ChangeSellerLimits
from app.features.parcels.domain.refused_goods import CURRENT_LIST, LISTS, RefusedGoods
from app.features.parcels.ports import NewLimits
from app.features.parcels.router.addresses import AddressItem
from app.features.parcels.router.fields import Amount, Reason
from app.features.parcels.router.partners import Partners
from app.features.parcels.wiring import (
    collection_address,
    collection_address_queries,
    seller_limit_queries,
    seller_limits,
)
from app.shared.access import Permission
from app.shared.http.access import requires
from app.shared.http.dependencies import RequestModel
from app.shared.http.reads import SignedInReads
from app.shared.http.views import ReadView
from app.shared.http.writes import Latest, Replay, SignedInWrites, replays
from app.shared.ports import Subject
from app.shared.uow import UnitOfWork

router = APIRouter(tags=["selling"])

FirstVersion = Annotated[int, Field(ge=0, le=2_147_483_646, strict=True)]


class RefusedGoodsView(ReadView):
    list_version: int = Field(description="Send it with the answer when you book.")
    categories: list[RefusedGoods]


class NewCollectionAddress(RequestModel):
    """version is 0 when there is none yet."""

    version: FirstVersion
    address_id: UUID


class CollectionAddressView(ReadView):
    model_config = ConfigDict(from_attributes=True)

    version: int
    updated_at: datetime
    address: AddressItem


class SellerLimitsItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    seller_id: UUID
    version: int
    parcels_per_day: int
    max_declared_value: Decimal
    in_good_standing_since: datetime | None
    delivered_parcels: int = Field(description="Stops counting at the number that is needed.")
    may_be_raised: bool = Field(description="Whether the seller has earned higher limits.")


class SellerLimitsView(SellerLimitsItem, ReadView):
    pass


class SellerLimitsChange(RequestModel):
    version: FirstVersion
    parcels_per_day: Annotated[int, Field(ge=1, le=100_000, strict=True)]
    max_declared_value: Amount
    reason: Reason


@router.get(
    "/refused-goods",
    response_model=RefusedGoodsView,
    dependencies=[requires(Permission.PARCELS_BOOK)],
)
def read_refused_goods(reads: SignedInReads) -> Any:
    answer = {"list_version": CURRENT_LIST, "categories": LISTS[CURRENT_LIST]}
    return reads.run(lambda session: answer, view=RefusedGoodsView)


@router.get(
    "/collection-address",
    response_model=CollectionAddressView,
    dependencies=[requires(Permission.PARCELS_BOOK)],
)
def read_collection_address(reads: SignedInReads) -> Any:
    actor = reads.context.actor
    return reads.run(
        lambda session: collection_address_queries(session).own(actor),
        view=CollectionAddressView,
    )


def _own_address(uow: UnitOfWork) -> Any:
    return collection_address_queries(uow.session).own(uow.context.actor)


@router.put(
    "/collection-address",
    response_model=CollectionAddressView,
    dependencies=[requires(Permission.ORGANISATIONS_UPDATE)],
)
@replays(
    Replay.rebuilt(
        keep=lambda place: {"version": place.version}, load=lambda uow, kept: _own_address(uow)
    )
)
def set_collection_address(sent: NewCollectionAddress, writes: SignedInWrites) -> Any:
    """Where your parcels are picked up. A quote has to start in its area."""
    actor = writes.context.actor
    command = SetCollectionAddress(sent.address_id, sent.version)

    def change(uow: UnitOfWork) -> Any:
        collection_address(uow).set(command)
        return _own_address(uow)

    return writes.run(
        change,
        permit=lambda uow: collection_address(uow).permit(),
        view=CollectionAddressView,
        latest=Latest(
            Subject("collection_address", actor.organisation_id or UUID(int=0)),
            lambda session: collection_address_queries(session).own(actor),
        ),
    )


@router.get(
    "/seller-limits/{seller_id}",
    response_model=SellerLimitsView,
    dependencies=[requires(Permission.SELLER_LIMITS_MANAGE)],
)
def read_seller_limits(seller_id: UUID, reads: SignedInReads, partners: Partners) -> Any:
    actor, now = reads.context.actor, reads.context.now()
    return reads.run(
        lambda session: seller_limit_queries(session, partners, now).one(actor, seller_id, now),
        view=SellerLimitsView,
    )


@router.put(
    "/seller-limits/{seller_id}",
    response_model=SellerLimitsView,
    dependencies=[requires(Permission.SELLER_LIMITS_MANAGE)],
)
def change_seller_limits(
    seller_id: UUID, sent: SellerLimitsChange, writes: SignedInWrites, partners: Partners
) -> Any:
    """may_be_raised advises. It does not stop you, and the audit trail keeps what it said.

    One person changes `parcels_per_day`, and sends `max_declared_value` as it is. Another value for
    that takes two people (`second_person_needed`): ask for the setting `sellers.max_declared_value`
    of this seller at `/setting-requests`."""
    actor, now = writes.context.actor, writes.context.now()
    limits = NewLimits(sent.parcels_per_day, sent.max_declared_value)
    command = ChangeSellerLimits(seller_id, sent.version, limits, sent.reason)

    def change(uow: UnitOfWork) -> Any:
        seller_limits(uow, partners).change(command)
        return seller_limit_queries(uow.session, partners, now).one(actor, seller_id, now)

    return writes.run(
        change,
        permit=lambda uow: seller_limits(uow, partners).permit(),
        view=SellerLimitsView,
        latest=Latest(
            Subject("seller_limits", seller_id),
            lambda session: seller_limit_queries(session, partners, now).one(actor, seller_id, now),
        ),
    )
