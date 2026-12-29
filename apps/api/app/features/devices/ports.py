from collections.abc import Sequence
from typing import Protocol
from uuid import UUID

from app.features.devices.domain import Device, Owner
from app.shared.request_context import Actor
from app.shared.scope import Scope
from app.shared.secret import Secret
from easylocker_rules import PublicKey


class Devices(Protocol):
    def add(self, device: Device, sealed_verifier: bytes) -> None:
        """Raises Conflict with code key_taken when the key is already registered."""

    def find_by_key(self, key: PublicKey) -> Device | None:
        """For the holder of the key only, who has just proved it. Locks the row."""

    def lock(self, reach: Scope, device_ids: Sequence[UUID]) -> dict[UUID, Device]:
        """Holds the rows until the transaction ends, always in the order of their ids."""

    def lock_owner(self, owner: Owner) -> None:
        """Two devices of one owner cannot both be their first."""

    def owner_has_any(self, owner: Owner) -> bool:
        """In any status, so a revoked device does not make the next one a first one."""

    def active_of(self, user_id: UUID, organisation_id: UUID) -> Sequence[UUID]:
        """A person's own phones there that work, or wait to be approved."""

    def save(self, device: Device, expected_version: int) -> None: ...

    def save_log(self, device: Device) -> None:
        """What syncing changes. It moves no version, so it never makes a person's change stale.
        The row must be locked."""

    def sealed_verifier(self, device_id: UUID) -> bytes: ...


class VerifierKeys(Protocol):
    """The random secret each device checks codes with. Unrelated to its signing key."""

    def new(self) -> Secret: ...

    def seal(self, device_id: UUID, secret: Secret) -> bytes: ...

    def open(self, device_id: UUID, sealed: bytes) -> Secret: ...


class People(Protocol):
    def work_with_a_phone(self, user_id: UUID, organisation_id: UUID) -> bool:
        """Whether a role of theirs there still lets them pair one."""


class Sites(Protocol):
    def organisation_of(self, actor: Actor, location_id: UUID) -> UUID:
        """Raises NotFound for a location the actor may not see."""
