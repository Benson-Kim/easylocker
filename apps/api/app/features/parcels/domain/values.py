from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Literal, get_args

from app.features.parcels.domain.errors import (
    InvalidParcelDataError,
    NaiveTimeError,
    PhoneNotConfirmedError,
    ProhibitedItemsNotAcceptedError,
)
from app.features.parcels.domain.money import Money
from app.features.parcels.domain.refused_goods import RefusedGoodsAnswer
from app.features.parcels.domain.sealed_goods import SealedGoods
from easylocker_rules import (
    InvalidRuleInputError,
    ParcelSize,
    generate_tracking_number,
    normalise_phone,
    parse_tracking_number,
    phone_suffix,
)

DestinationKind = Literal["DOOR", "POINT", "LOCKER"]
PlaceKind = Literal["SELLER", "LOCATION", "ADDRESS"]


def require_text(value: str, name: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise InvalidParcelDataError(f"{name} is missing")


def require_aware(moment: datetime) -> None:
    if moment.utcoffset() is None:
        raise NaiveTimeError("a time must carry its time zone")


def require_member(value: object, names: Any, name: str) -> None:
    """`names` is a Literal type. Its values are checked because callers pass stored text."""
    if value not in get_args(names):
        raise InvalidParcelDataError(f"{name} is not one of the known names")


def parcel_size(length_mm: int, width_mm: int, height_mm: int, weight_g: int) -> ParcelSize:
    try:
        return ParcelSize(length_mm, width_mm, height_mm, weight_g)
    except InvalidRuleInputError as error:
        raise InvalidParcelDataError("dimensions and weight are whole numbers above 0") from error


@dataclass(frozen=True)
class TrackingNumber:
    value: str

    def __post_init__(self) -> None:
        if parse_tracking_number(self.value) != self.value:
            raise InvalidParcelDataError("the tracking number is not valid")

    @classmethod
    def parse(cls, text: str) -> "TrackingNumber":
        value = parse_tracking_number(text)
        if value is None:
            raise InvalidParcelDataError("the tracking number is not valid")
        return cls(value)

    @classmethod
    def generate(cls, random_below: Callable[[int], int]) -> "TrackingNumber":
        return cls(generate_tracking_number(random_below))


@dataclass(frozen=True)
class ConfirmedPhone:
    """An E.164 number that was entered twice, or read back, and matched."""

    e164: str = field(repr=False)

    def __post_init__(self) -> None:
        try:
            phone_suffix(self.e164)
        except InvalidRuleInputError as error:
            raise InvalidParcelDataError("the phone number is not in E.164 form") from error

    @classmethod
    def from_entries(cls, entered: str, confirmation: str, country: str) -> "ConfirmedPhone":
        try:
            number = normalise_phone(entered, country)
            repeated = normalise_phone(confirmation, country)
        except InvalidRuleInputError as error:
            raise InvalidParcelDataError("no phone rule covers this country") from error
        if number is None:
            raise InvalidParcelDataError("the phone number is not valid")
        if number != repeated:
            raise PhoneNotConfirmedError("the phone number and its confirmation differ")
        return cls(number)


@dataclass(frozen=True)
class RecipientSnapshot:
    name: str = field(repr=False)
    phone: ConfirmedPhone
    email: str | None = field(default=None, repr=False)

    def __post_init__(self) -> None:
        require_text(self.name, "the recipient's name")


@dataclass(frozen=True)
class DeclaredContents:
    description: str = field(repr=False)
    declared_value: Money | None
    prohibited_items_accepted_at: datetime
    refused_goods_version: int | None = None
    """The list the seller answered. None on a parcel booked before there was one."""
    sealed_goods: SealedGoods | None = None
    """Why the recipient may not open it before they paid. None for almost everything."""
    is_discreet: bool = False
    """The recipient reads who sent it and what it is only after they showed that they hold the
    phone. Whoever hands the parcel on is told neither."""

    def __post_init__(self) -> None:
        require_text(self.description, "the contents description")
        require_aware(self.prohibited_items_accepted_at)
        if self.sealed_goods is not None:
            require_member(self.sealed_goods, SealedGoods, "a kind of sealed goods")

    @classmethod
    def declare(
        cls,
        description: str,
        declared_value: Money | None,
        *,
        accepts_prohibited_items_rule: bool,
        refused_goods: RefusedGoodsAnswer,
        now: datetime,
        sealed_goods: SealedGoods | None = None,
        is_discreet: bool = False,
    ) -> "DeclaredContents":
        if accepts_prohibited_items_rule is not True:
            raise ProhibitedItemsNotAcceptedError("the prohibited-items rule was not accepted")
        refused_goods.require_none()
        return cls(
            description, declared_value, now, refused_goods.list_version, sealed_goods, is_discreet
        )


@dataclass(frozen=True)
class Place:
    """Where a leg starts or ends. Unlike a holder, it can be a door address."""

    kind: PlaceKind
    id: str

    def __post_init__(self) -> None:
        require_member(self.kind, PlaceKind, "a place kind")
        require_text(self.id, "a place id")


@dataclass(frozen=True)
class Destination:
    kind: DestinationKind
    location_id: str | None = None
    address_id: str | None = None

    def __post_init__(self) -> None:
        require_member(self.kind, DestinationKind, "a destination kind")
        wanted, other = (
            (self.address_id, self.location_id)
            if self.kind == "DOOR"
            else (self.location_id, self.address_id)
        )
        if not wanted or other is not None:
            raise InvalidParcelDataError(
                "a door needs only an address, a point or locker needs only a location"
            )

    @property
    def place(self) -> Place:
        if self.address_id is not None:
            return Place("ADDRESS", self.address_id)
        return Place("LOCATION", self.location_id or "")

    def is_point(self, location_id: str) -> bool:
        return self.kind == "POINT" and self.location_id == location_id

    def is_locker(self, location_id: str) -> bool:
        return self.kind == "LOCKER" and self.location_id == location_id
