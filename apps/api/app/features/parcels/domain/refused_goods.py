from collections.abc import Collection, Mapping
from dataclasses import dataclass
from types import MappingProxyType
from typing import Literal

from app.features.parcels.domain.errors import ContentsRefusedError, RefusedGoodsListChangedError

RefusedGoods = Literal[
    "CASH",
    "MEDICINES",
    "ALCOHOL",
    "TOBACCO",
    "PERISHABLES",
    "WEAPONS",
    "ILLEGAL_DRUGS",
    "EXPLOSIVES",
    "POISONS",
    "LIVE_ANIMALS",
    "WILDLIFE_GOODS",
    "COUNTERFEITS",
    "JEWELLERY",
    "IDENTITY_AND_CARDS",
    "LOOSE_BATTERIES",
    "BARE_BLADES",
]

LISTS: Mapping[int, tuple[RefusedGoods, ...]] = MappingProxyType(
    {
        1: ("CASH", "MEDICINES", "ALCOHOL", "TOBACCO", "PERISHABLES"),
        2: (
            "CASH",
            "MEDICINES",
            "ALCOHOL",
            "TOBACCO",
            "PERISHABLES",
            "WEAPONS",
            "ILLEGAL_DRUGS",
            "EXPLOSIVES",
            "POISONS",
            "LIVE_ANIMALS",
            "WILDLIFE_GOODS",
            "COUNTERFEITS",
            "JEWELLERY",
            "IDENTITY_AND_CARDS",
            "LOOSE_BATTERIES",
            "BARE_BLADES",
        ),
    }
)
"""A parcel records the version its seller answered, so a list never changes. Add a new one."""

CURRENT_LIST = max(LISTS)


@dataclass(frozen=True)
class RefusedGoodsAnswer:
    """What the seller said about one version of the list. contains is empty when the parcel
    holds none of it."""

    list_version: int
    contains: frozenset[RefusedGoods]

    @classmethod
    def of(cls, list_version: int, contains: Collection[RefusedGoods]) -> "RefusedGoodsAnswer":
        return cls(list_version, frozenset(contains))

    def require_none(self) -> None:
        if self.list_version != CURRENT_LIST:
            raise RefusedGoodsListChangedError(CURRENT_LIST)
        if self.contains:
            raise ContentsRefusedError(tuple(sorted(self.contains)))
