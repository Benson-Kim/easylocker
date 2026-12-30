from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from typing import Any, Protocol
from uuid import UUID
from zoneinfo import ZoneInfo

from app.features.messages.domain.expected_day import Pace, WorkingDays
from app.features.messages.domain.kinds import Kind, Language, Patience
from app.features.messages.domain.message import Answer, OutgoingMessage, Report
from app.features.messages.domain.numbers import ParcelNumber
from app.features.messages.domain.quiet_hours import QuietHours
from app.features.messages.domain.routes import Route
from app.features.messages.domain.support_hours import SupportHours
from app.shared.secret import Secret


@dataclass(frozen=True)
class Sms:
    """What leaves the server. `reference` is our own name for this attempt."""

    to: Secret
    text: Secret
    reference: UUID


class UnreadableReport(Exception):
    """What was sent is not a report of this provider."""


class SmsProvider(Protocol):
    @property
    def name(self) -> str: ...

    @property
    def names_attempts_itself(self) -> bool:
        """False when it uses our reference, so that a lost answer can still be looked up."""

    @property
    def can_be_asked(self) -> bool: ...

    def serves(self, phone: Secret) -> bool: ...

    def send(self, sms: Sms, timeout: timedelta) -> Answer:
        """Never raises for what the provider or the network does."""

    def ask(self, reference: str, timeout: timedelta) -> Report | None:
        """What became of it. None while nothing is final, or when nobody could be asked."""

    def read(self, body: bytes, signature: str | None) -> Sequence[Report]:
        """The final ones in a call of the provider. Raises UnreadableReport."""


@dataclass(frozen=True)
class Standing:
    """What is true at the moment of sending. `needed` is false once nobody has to hear it."""

    phone: Secret | None = None
    code: Secret | None = None
    fields: Mapping[str, Any] = field(default_factory=dict, repr=False)
    language: Language | None = None
    reads_now_in: Language | None = None
    """Of the page in front of them. It goes before what they chose for messages."""
    numbers: Sequence[ParcelNumber] = ()
    names: Mapping[str, str] = field(default_factory=dict, repr=False)
    """Of somebody who is not the reader. They are said in the message and kept nowhere."""
    needed: bool = True


NOT_NEEDED = Standing(needed=False)


@dataclass(frozen=True)
class PhoneCheck:
    code: Secret
    works_until: datetime
    language: Language | None = None


class PhoneChecks(Protocol):
    def live(self, check_id: UUID) -> PhoneCheck | None:
        """The same code each time for one check, so that a second provider sends the same. None
        once it was used, replaced or is over, and when the phone was corrected since."""


class Facts(Protocol):
    def of(self, message: OutgoingMessage) -> Standing:
        """Read again before each attempt, in its transaction."""


@dataclass(frozen=True)
class Preference:
    language: Language
    stopped: Collection[Kind] = ()


class Preferences(Protocol):
    def of(self, phone: Secret) -> Preference | None: ...

    def save(self, phone: Secret, preference: Preference, now: datetime) -> None: ...


class Messages(Protocol):
    def add(self, message: OutgoingMessage) -> bool:
        """False when one with the same key is there already, also from a transaction that has just
        ended."""

    def lock(self, message_id: UUID) -> OutgoingMessage | None: ...

    def with_key(self, key: str) -> OutgoingMessage | None:
        """Locks it."""

    def with_reference(self, provider: str, reference: str) -> tuple[OutgoingMessage, UUID] | None:
        """The message, locked, and which of its attempts."""

    def is_taken(self, provider: str, reference: str) -> bool:
        """Whether another message has this name already. Locks nothing."""

    def newest_for_grant(self, grant_id: UUID, person_id: UUID | None) -> OutgoingMessage | None:
        """Locks nothing."""

    def save(self, message: OutgoingMessage, expected_version: int) -> None: ...

    def arrived_of_latest(self, provider: str, *, due_before: datetime) -> tuple[int, int]:
        """How many of the provider's latest messages arrived, and out of how many. Only those
        whose time for a report is over count."""

    def stuck_since(self, before: datetime) -> datetime | None:
        """The longest that a message has found no way out, when that is since `before`."""


class Routes(Protocol):
    def of(self, providers: Sequence[str]) -> Sequence[Route]:
        """In the same order. Locks nothing."""

    def lock(self, provider: str) -> Route: ...

    def save(self, route: Route, now: datetime) -> None: ...


class EarlyReports(Protocol):
    def keep(self, provider: str, report: Report, now: datetime) -> None:
        """One for each reference. That it arrived replaces that it did not."""

    def take(self, provider: str, reference: str) -> Report | None: ...

    def forget_before(self, moment: datetime) -> int: ...


class Outages(Protocol):
    def begin(self, since: datetime, now: datetime) -> bool:
        """False when one is going on."""

    def end(self, now: datetime) -> datetime | None:
        """Since when the one that ended had been going on."""


@dataclass(frozen=True)
class MessageRules:
    zone: ZoneInfo
    language: Language
    quiet: QuietHours
    patience: Patience
    most_sends: int
    provider_timeout: timedelta
    alarm_after: timedelta
    take_over_within: timedelta


@dataclass(frozen=True)
class Contact:
    """How people reach us. No phone while nobody has chosen one."""

    phone: str | None
    opens_hour: int
    closes_hour: int
    zone: ZoneInfo = field(repr=False)

    @property
    def hours(self) -> SupportHours:
        return SupportHours(self.opens_hour, self.closes_hour, self.zone)


class RulesInForce(Protocol):
    def at(self, moment: datetime) -> MessageRules: ...


@dataclass(frozen=True)
class ParcelNews:
    """What the messages about a parcel follow from."""

    parcel_id: UUID
    seller_id: UUID
    is_on_its_way: bool
    is_there: bool
    goes_back: bool
    pays_seller: bool


@dataclass(frozen=True)
class WaitingParcel:
    parcel_id: UUID
    seller_id: UUID
    deadline: datetime
    arrived_at: datetime


@dataclass(frozen=True)
class MovingParcel:
    parcel_id: UUID
    seller_id: UUID
    phone: Secret
    left_at: datetime
    is_out: bool


class ParcelsToTellAbout(Protocol):
    def news(self, parcel_id: UUID) -> ParcelNews | None: ...

    def was_told(self, parcel_id: UUID) -> bool:
        """Whether its recipient was sent anything before."""

    def last_days(self, now: datetime, until: datetime) -> Sequence[WaitingParcel]:
        """Those that wait for their recipient and whose time ends in between."""

    def on_the_way(self) -> Sequence[MovingParcel]:
        """Every parcel that left its seller and is not there yet."""

    def people_to_tell(self, seller_id: UUID) -> Sequence[UUID]:
        """Who hears of a seller's parcels."""


@dataclass(frozen=True)
class LateRules:
    pace: Pace
    calendar: WorkingDays
    most_notices: int


class LateRulesInForce(Protocol):
    def late_at(self, moment: datetime) -> LateRules: ...


class ToldDays(Protocol):
    def last_told(
        self, parcel_ids: Collection[UUID], kind: Kind
    ) -> Mapping[UUID, tuple[date, int]]:
        """The last day each was announced for, and how often one was."""


class Recipients(Protocol):
    def phone_of(self, parcel_id: UUID) -> Secret | None: ...

    def corrected_at(self, parcel_ids: Collection[UUID]) -> Mapping[UUID, datetime]:
        """When the recipient's number was last corrected. Whatever was sent before went to
        another phone. A parcel that was never corrected is not in it."""
