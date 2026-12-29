from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from decimal import Decimal
from enum import Enum
from typing import Any, Protocol
from uuid import UUID

from app.features.access_grants.domain.batch import Algorithm, GrantBatch
from app.features.access_grants.domain.grant import (
    AccessGrant,
    GrantLimits,
    GrantPurpose,
    GrantScope,
)
from app.features.access_grants.domain.guess_guard import GuessLimits, RecentFailures
from app.features.access_grants.domain.holder import CodeHolder
from app.features.access_grants.domain.needs import ParcelFacts
from app.features.access_grants.domain.sealing import CodeGenerator, ServerKey
from app.shared.scope import Scope
from app.shared.secret import Secret
from easylocker_rules import CodeEntry, Grant, Holder

__all__ = ["CodeGenerator"]


@dataclass(frozen=True)
class Stored:
    """A grant as it was loaded, with the version to save it over."""

    grant: AccessGrant
    holder: CodeHolder
    version: int


@dataclass(frozen=True)
class OpenGrant:
    id: UUID
    scope: GrantScope


class HoldsOnParcels(Protocol):
    def is_on_hold(self, parcel_id: UUID) -> bool: ...


class AccessGrants(Protocol):
    """Every read but `parcel_of`, `overdue` and `latest_live` locks the rows, always the lower
    generation first, so that a grant is locked before its replacement."""

    def parcel_of(self, grant_id: UUID) -> UUID | None: ...

    def find(self, grant_id: UUID) -> Stored | None: ...

    def find_all(self, grant_ids: Collection[UUID]) -> Sequence[Stored]: ...

    def live_of_parcel(self, parcel_id: UUID) -> Sequence[Stored]:
        """Also those whose time is over and that nobody has closed yet."""

    def bundle(self, grant_id: UUID, bundle: UUID) -> None:
        """Its code is that of the others in this bundle."""

    def in_bundle(self, bundle: UUID) -> Collection[UUID]: ...

    def announce(self, grant_id: UUID) -> bool:
        """True the first time: its holder has to be sent the code now."""

    def take_back_announcement(self, grant_id: UUID) -> None:
        """It was not sent after all, so it can be announced again."""

    def latest(self, scope: GrantScope) -> Stored | None:
        """The newest grant for the same parcel, leg and purpose, whatever its status."""

    def codes_tried(self, scope: GrantScope) -> int:
        """How many codes for the same hand-off had a wrong try since the last one was used."""

    def live_on(self, device_id: UUID) -> Sequence[Stored]: ...

    def held_by(self, device_id: UUID) -> Collection[UUID]:
        """Live grants the device was sent and has not been told to forget. Locks nothing."""

    def closed_on(self, device_id: UUID, limit: int) -> Sequence[UUID]:
        """Closed grants the device has not been told to forget. Locks nothing."""

    def open_for(self, parcel_ids: Collection[UUID]) -> Sequence["OpenGrant"]:
        """What could be sent to a device for these parcels now. Locks nothing."""

    def overdue(self, now: datetime, limit: int) -> Sequence[UUID]: ...

    def add(self, grant: AccessGrant, holder: CodeHolder, sealed_code: bytes) -> None: ...

    def save(self, stored: Stored) -> int:
        """Returns the new version. The code is cleared as soon as the grant is not live."""

    def sealed_code(self, grant_id: UUID) -> bytes | None:
        """The only read of the encrypted code. None once the grant is closed."""


class Rejections(Protocol):
    def add(
        self, grant: AccessGrant, *, location_id: UUID | None, source_id: UUID, at: datetime
    ) -> None: ...

    def recent(
        self, *, parcel_id: UUID, location_id: UUID | None, source_id: UUID, since: datetime
    ) -> RecentFailures: ...


@dataclass(frozen=True)
class StoredBatch:
    batch: GrantBatch
    signature: str = field(repr=False)
    alg: Algorithm
    key_id: str

    def to_wire(self) -> dict[str, Any]:
        """The message as the device receives it."""
        return {**self.batch.body(self.alg, self.key_id), "signature": self.signature}


class GrantBatches(Protocol):
    def last_sequence(self, device_id: UUID) -> int: ...

    def add(self, batch: StoredBatch, sent_at: datetime) -> None:
        """Raises Conflict when another batch took the number."""

    def after(self, device_id: UUID, number: int, limit: int) -> Sequence[StoredBatch]:
        """Oldest first, with the bytes that were signed."""

    def acknowledge(self, device_id: UUID, through: int, at: datetime) -> Sequence[UUID]:
        """Returns the grants armed by the batches this newly acknowledges."""


class SecondPerson(Protocol):
    def require(self, approval_id: UUID, grant_id: UUID, person_id: UUID) -> None:
        """Spends an approval that two people gave for replacing this code, one of them this
        person. Raises Conflict or Forbidden."""


class Parcels(Protocol):
    def lock(self, reach: Scope, parcel_id: UUID) -> ParcelFacts | None:
        """None when the parcel is outside the reach, as if it did not exist."""

    def leave_time_to_collect(self, parcel_id: UUID) -> None:
        """The recipient has just got a code after they had none that worked."""


class DeviceKeys(Protocol):
    def lock_active(self, device_id: UUID) -> bytes | None:
        """The device's own verifier key, 32 bytes or more. Holds the device's row until the
        transaction ends. None unless the device is active."""


@dataclass(frozen=True)
class DeviceStanding:
    """`speaks_for` is None for a device that checks no codes for a person or a place, such as a
    locker's controller."""

    status: str
    speaks_for: Holder | None


@dataclass(frozen=True)
class Colleague:
    rider_id: UUID
    name: str = field(repr=False)


class Colleagues(Protocol):
    def giver(self, device_id: UUID) -> Holder | None:
        """The rider an active phone speaks for. None for the phone of a place."""

    def find(self, device_id: UUID, phone: str) -> Colleague | None:
        """A rider of the organisation the phone was paired for. None for anybody else, so that
        nobody can try out numbers."""


class DeviceRegister(DeviceKeys, Protocol):
    def standing_of(self, device_id: UUID) -> DeviceStanding:
        """Of a device that has just proved who it is."""


class ExpectedParcels(Protocol):
    def page(self, holder: Holder, after: UUID | None, limit: int) -> Sequence[ParcelFacts]:
        """Parcels that have not ended and that this holder has, waits for or is to carry, in the
        order of their ids. Locks nothing."""

    def tracking_numbers(self, parcel_ids: Collection[UUID]) -> Mapping[UUID, str]: ...


class AnsweredPayments(Protocol):
    def among(self, parcel_ids: Collection[UUID]) -> Collection[UUID]:
        """Those whose seller said that the payment on delivery came, or waived it. An answer is
        never taken back."""


class ServerKeys(Protocol):
    @property
    def current(self) -> ServerKey: ...

    def named(self, key_id: str) -> ServerKey: ...


class CodeVault(Protocol):
    """Encrypts a code together with the phone number it was made for."""

    def seal(self, grant_id: UUID, entry: CodeEntry, phone: str | None) -> bytes: ...

    def open(self, grant_id: UUID, sealed: bytes) -> CodeEntry: ...

    def phone_of(self, grant_id: UUID, sealed: bytes) -> str | None: ...


class BatchSigner(Protocol):
    @property
    def alg(self) -> Algorithm: ...

    @property
    def key_id(self) -> str: ...

    def sign(self, message: bytes) -> str:
        """64 bytes in lower-case hexadecimal."""


@dataclass(frozen=True)
class RulesInForce:
    limits: GrantLimits
    guesses: GuessLimits
    guess_window: timedelta
    clock_skew: timedelta
    hand_on_within: timedelta
    second_person_above: Decimal


class GrantRules(Protocol):
    def at(self, moment: datetime) -> RulesInForce: ...


@dataclass(frozen=True)
class CodeMessage:
    """What a text is made of. Whoever makes it never keeps it."""

    holder: CodeHolder
    purpose: GrantPurpose
    parcel_id: UUID
    expires_at: datetime
    code: Secret
    is_another: bool = False
    """The holder had a code for this before. The text then says what to do when they have the
    parcel already."""
    parcels: int = 1
    """How many the code is for. The text says it, and the holder counts them before they give the
    code."""


class CodeNotifier(Protocol):
    """Joins a transaction and sends after it. It opens the code at the moment of sending, through
    Delivering, and finds the holder's address itself."""

    def code_ready(self, grant_id: UUID, *, event_id: UUID) -> None: ...

    def bundle_ready(self, bundle: UUID, *, event_id: UUID) -> None:
        """To the colleague who takes over parcels: one code for all of them."""

    def locked(self, parcel_id: UUID, *, event_id: UUID) -> None:
        """To the recipient: somebody typed wrong codes, support will call, no time is lost."""


class DeviceGrants(Protocol):
    """What the custody applier asks. Every call joins its transaction, which already holds the
    device and the parcel."""

    def for_event(self, grant_id: UUID, device_id: UUID, handover_id: UUID) -> Grant | None:
        """Locks the grant. None when it does not exist, or when this device never had it and the
        code was not typed online for this hand-off."""

    def consume(
        self, grant_id: UUID, device_id: UUID, handover_id: UUID, effective_at: datetime
    ) -> None:
        """After the shared rule accepted the event, judging what `for_event` returned."""

    def revoke_all_on(self, device_id: UUID) -> int:
        """Every live grant that was sent to this device. Harmless when repeated."""

    def reject(
        self, grant_id: UUID, device_id: UUID, sequence: int, location_id: UUID | None = None
    ) -> bool:
        """A device reported a wrong code. False when it changes nothing: unknown grant, never
        sent to this device, already counted, used or locked."""


class ResendReason(str, Enum):
    NOT_RECEIVED = "not_received"
    LOST = "lost"
    PHONE_CHANGED = "phone_changed"


class ReplaceReason(str, Enum):
    LOCKED_OUT = "locked_out"
    SEEN_BY_OTHERS = "seen_by_others"
    EXPIRED = "expired"
    NOT_WORKING = "not_working"
