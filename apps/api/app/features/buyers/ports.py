from collections.abc import Callable, Collection, Sequence
from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal
from typing import Literal, Protocol
from uuid import UUID

from app.features.buyers.domain.code_state import Code, LastMessage
from app.features.buyers.domain.phone_check import PhoneCheck, Wish
from app.features.buyers.domain.story import Happening
from app.features.buyers.domain.visit import ParcelLink, Visit
from app.features.buyers.domain.waiting import Place
from app.shared.ports import AuditTrail
from app.shared.scope import Scope
from app.shared.secret import Secret
from easylocker_rules.custody import ParcelState

__all__ = ["AuditTrail"]


@dataclass(frozen=True)
class KnownParcel:
    """What the way in needs to know. Nothing of it is ever sent."""

    id: UUID
    number: Secret
    phone: Secret
    status: ParcelState
    changed_at: datetime = field(repr=False)


class Parcels(Protocol):
    def with_number(self, number: Secret) -> KnownParcel | None: ...

    def with_id(self, parcel_id: UUID, scope: Scope | None = None) -> KnownParcel | None:
        """Within the scope, when a seller asks for one of theirs."""


class Visits(Protocol):
    def add(self, visit: Visit) -> None: ...

    def save(self, visit: Visit) -> None: ...

    def with_token(self, token_hash: bytes) -> Visit | None: ...

    def end(self, visit: Visit) -> None: ...


class Links(Protocol):
    def add(self, link: ParcelLink) -> None: ...

    def save(self, link: ParcelLink) -> None: ...

    def with_token(self, token_hash: bytes) -> ParcelLink | None:
        """Locked until the transaction ends, so that only one press is the first."""


class Tokens(Protocol):
    def new(self) -> Secret: ...

    def hash(self, token: Secret) -> bytes: ...

    def mark(self, token: Secret, phone: Secret) -> bytes:
        """Only somebody who holds the token can tell which phone it was made for."""


Payment = Literal["nothing", "to_pay", "said_paid", "settled"]


@dataclass(frozen=True)
class Door:
    area: str | None = field(repr=False)
    near: str = field(repr=False)


Found = Literal["record_found", "taker_described", "found_elsewhere", "our_mistake", "not_found"]


@dataclass(frozen=True)
class OurWord:
    """Our staff wrote down that the recipient has it. No device recorded that."""

    written_at: datetime
    object_until: datetime
    denied_at: datetime | None
    found: Found | None


@dataclass(frozen=True)
class SeenParcel:
    """A parcel as other features know it, without anything that is not the recipient's business."""

    number: str
    seller: str
    contents: str
    status: ParcelState
    goes_back: bool
    is_in_doubt: bool
    is_code_locked: bool
    place: Place | None
    door: Door | None
    amount: Decimal
    currency: str
    payment: Payment
    sealed_goods: str | None
    deadline: datetime | None
    time_stands_still_since: datetime | None
    expected_on: date | None
    is_late: bool
    refusal_reason: str | None
    news: Sequence[Happening]
    has_earlier_news: bool
    our_word: OurWord | None = None


class DeniesDeliveries(Protocol):
    def never_got_it(self, parcel_id: UUID) -> None:
        """Raises Conflict: not_by_our_word, already_said or too_late_to_object."""


@dataclass(frozen=True)
class NumberChange:
    """Somebody asked us to send the code to another phone. The one it has now can stop that."""

    takes_effect_at: datetime
    is_stopped: bool


class StopsNumberChanges(Protocol):
    def stop(self, parcel_id: UUID) -> bool:
        """False when no change is on its way."""


@dataclass(frozen=True)
class SentMessage:
    kind: str
    at: datetime


@dataclass(frozen=True)
class Preferences:
    language: str
    stopped: frozenset[str]
    can_be_stopped: frozenset[str]
    saved_at: datetime | None


class ChoosesMessages(Protocol):
    def choose(self, parcel_id: UUID, language: str, stopped: Collection[str]) -> None: ...


class WhatBuyersSee(Protocol):
    """Of a parcel whose recipient was let in. A corrected phone belongs to another person."""

    def parcel(self, parcel_id: UUID) -> SeenParcel: ...

    def phone_corrected_at(self, parcel_id: UUID) -> datetime | None: ...

    def number_change(self, parcel_id: UUID) -> NumberChange | None: ...

    def code(self, parcel_id: UUID) -> Code: ...

    def is_refused(self, parcel_id: UUID) -> bool:
        """By themselves or as somebody else wrote it, and they did not take it since."""

    def can_be_collected(self, parcel_id: UUID) -> bool:
        """It waits at a shop for its recipient, or can still get to one."""

    def sent(self, parcel_id: UUID) -> Sequence[SentMessage]: ...

    def preferences(self, parcel_id: UUID) -> Preferences: ...

    def last_code_message(self, parcel_id: UUID, since: datetime) -> LastMessage | None: ...

    def no_message_leaves_since(self) -> datetime | None: ...


class CodesAgain(Protocol):
    def send_again(self, parcel_id: UUID, count: Callable[[], None]) -> None: ...

    def replace(self, parcel_id: UUID, reason: str) -> bool:
        """False when the old one still works, or when none was sent yet."""


NoMoreTime = Literal[
    "goes_back",
    "not_waiting",
    "refused",
    "in_doubt",
    "time_stands_still",
    "place_is_closing",
    "no_more_time",
    "place_is_full",
]


@dataclass(frozen=True)
class MoreTime:
    """What asking for more time would do now, or why it does nothing."""

    was_given: bool
    last_day: datetime | None = None
    new_last_day: datetime | None = None
    times_left: int = 0
    not_possible: NoMoreTime | None = None


class GivesMoreTime(Protocol):
    def of(self, parcel_id: UUID) -> MoreTime: ...

    def give(self, parcel_id: UUID, last_day: datetime) -> None:
        """`last_day` is the one they saw, so that pressing twice gives it once."""


RefusalReason = Literal["NOT_ORDERED", "CHANGED_MIND"]


class RefusesParcels(Protocol):
    def refuse(
        self, parcel_id: UUID, reason: RefusalReason, proved_by: str
    ) -> Literal["not_sent", "goes_back"]: ...


class TellsRecipients(Protocol):
    def phone_check(self, parcel_id: UUID, check_id: UUID, wish: Wish) -> None: ...

    def will_not_be_sent(self, parcel_id: UUID) -> None:
        """The recipient and the seller. What goes back is told by whoever announces a refusal."""

    def other_collector(self, parcel_id: UUID, at: datetime) -> None: ...


class CheckCodes(Protocol):
    def of(self, check_id: UUID) -> Secret: ...

    def matches(self, check_id: UUID, code: Secret) -> bool: ...


class PhoneChecks(Protocol):
    def add(self, check: PhoneCheck) -> None: ...

    def save(self, check: PhoneCheck) -> None: ...

    def newest_of(self, parcel_id: UUID) -> PhoneCheck | None:
        """Locked until the transaction ends."""

    def with_token(self, token_hash: bytes) -> PhoneCheck | None: ...

    def with_id(self, check_id: UUID) -> PhoneCheck | None: ...

    def sent_since(self, moment: datetime) -> int: ...

    def any_held_since(self, moment: datetime) -> bool: ...


@dataclass
class Said:
    """What the recipient of a parcel did about it so far."""

    parcel_id: UUID
    accepted_at: datetime | None = None
    code_asked_at: datetime | None = None
    refused_at: datetime | None = None
    collector_name: str | None = field(default=None, repr=False)
    collector_at: datetime | None = None
    collector_gone_at: datetime | None = None
    code_was_replaced: bool = False


class WhatTheySaid(Protocol):
    def of(self, parcel_id: UUID) -> Said: ...

    def lock(self, parcel_id: UUID) -> Said: ...

    def save(self, said: Said) -> None: ...
