import secrets
from collections.abc import Mapping, Sequence
from typing import Any
from uuid import UUID

import psycopg
from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.hashes import SHA256
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from sqlalchemy import exists, func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.features.devices.domain import Device, DeviceStatus, Owner
from app.features.devices.tables import DeviceRow, to_device
from app.features.identity.queries import holders_of
from app.features.locations.queries import LocationQueries
from app.shared.access import Permission
from app.shared.errors import Conflict
from app.shared.keys import KeyRing
from app.shared.request_context import Actor
from app.shared.scope import Scope
from app.shared.secret import Secret
from app.shared.tenancy import within
from app.shared.versioning import update_versioned
from easylocker_rules import PublicKey

VERSION_BYTES = 4
NONCE_BYTES = 12
VERIFIER_BYTES = 32
EVERYWHERE = Scope.all_organisations()
ACTIVE, REGISTERED = DeviceStatus.ACTIVE.value, DeviceStatus.REGISTERED.value


def _changing(device: Device) -> Mapping[str, Any]:
    revoked, held = device.revocation, device.suspension
    return {
        "status": device.status.value,
        "approved_by": device.approved_by,
        "approved_at": device.approved_at,
        "revoked_at": revoked.at if revoked else None,
        "revocation_reason": revoked.reason.value if revoked else None,
        "revoked_at_sequence": revoked.after_sequence if revoked else None,
        "revoked_by": revoked.by if revoked else None,
        "suspended_at": held.at if held else None,
        "suspension_reason": held.reason.value if held else None,
        "suspension_note": held.note if held else None,
        "suspended_by": held.by if held else None,
        "updated_at": device.updated_at,
    }


def _syncing(device: Device) -> Mapping[str, Any]:
    return {
        "acknowledged_through": device.log.acknowledged_through,
        "judged_through": device.log.judged_through,
        "last_sequence": device.log.last_sequence,
        "effective_at": device.log.effective_at,
        "last_contact_at": device.last_contact_at,
        "battery_pct": device.battery_pct,
        "flagged_at": device.flagged_at,
        "flag_reason": device.flag_reason,
    }


class SqlDevices:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, device: Device, sealed_verifier: bytes) -> None:
        key, owner, replaces = device.key.public, device.owner, device.replaces
        row = DeviceRow(
            id=device.id,
            version=device.version,
            kind=device.kind.value,
            organisation_id=owner.organisation_id,
            user_id=owner.user_id,
            location_id=owner.location_id,
            algorithm=key.alg,
            public_key=key.raw,
            key_fingerprint=key.fingerprint,
            claimed_protection=device.key.claimed_protection.value,
            sealed_verifier=sealed_verifier,
            registered_by=device.registered_by,
            app_version=device.app_version,
            model=device.model,
            replaces_device_id=replaces.device_id if replaces else None,
            replaced_last_sequence=replaces.last_sequence if replaces else None,
            created_at=device.created_at,
            **_changing(device),
            **_syncing(device),
        )
        try:
            with self._session.begin_nested():
                self._session.add(row)
        except IntegrityError as error:
            if isinstance(error.orig, psycopg.errors.UniqueViolation):
                raise Conflict("This key belongs to another device.", code="key_taken") from None
            raise

    def find_by_key(self, key: PublicKey) -> Device | None:
        statement = select(DeviceRow).where(DeviceRow.key_fingerprint == key.fingerprint)
        row = self._session.scalars(
            within(statement, DeviceRow, EVERYWHERE)
            .with_for_update()
            .execution_options(populate_existing=True)
        ).one_or_none()
        return to_device(row) if row else None

    def lock(self, reach: Scope, device_ids: Sequence[UUID]) -> dict[UUID, Device]:
        statement = select(DeviceRow).where(DeviceRow.id.in_(device_ids)).order_by(DeviceRow.id)
        rows = self._session.scalars(
            within(statement, DeviceRow, reach)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        return {row.id: to_device(row) for row in rows}

    def lock_owner(self, owner: Owner) -> None:
        name = f"device-owner/{owner.user_id or owner.location_id}"
        self._session.execute(select(func.pg_advisory_xact_lock(func.hashtextextended(name, 0))))

    def owner_has_any(self, owner: Owner) -> bool:
        found = within(
            select(DeviceRow.id).where(
                DeviceRow.user_id.is_not_distinct_from(owner.user_id),
                DeviceRow.location_id.is_not_distinct_from(owner.location_id),
            ),
            DeviceRow,
            EVERYWHERE,
        )
        return bool(self._session.scalar(select(exists(found))))

    def active_of(self, user_id: UUID, organisation_id: UUID) -> Sequence[UUID]:
        row = DeviceRow
        found = select(row.id).where(row.user_id == user_id, row.status.in_([ACTIVE, REGISTERED]))
        own = Scope.organisation(organisation_id)
        return self._session.scalars(within(found.order_by(row.id), row, own)).all()

    def save(self, device: Device, expected_version: int) -> None:
        update_versioned(
            self._session,
            DeviceRow,
            device.id,
            reach=EVERYWHERE,
            expected_version=expected_version,
            new_version=device.version,
            values=_changing(device),
        )

    def save_log(self, device: Device) -> None:
        statement = update(DeviceRow).where(DeviceRow.id == device.id).values(**_syncing(device))
        self._session.execute(
            within(statement, DeviceRow, EVERYWHERE).execution_options(synchronize_session=False)
        )

    def sealed_verifier(self, device_id: UUID) -> bytes:
        statement = select(DeviceRow.sealed_verifier).where(DeviceRow.id == device_id)
        sealed: bytes = self._session.scalars(within(statement, DeviceRow, EVERYWHERE)).one()
        return sealed


class PeopleFromRoles:
    def __init__(self, session: Session) -> None:
        self._session = session

    def work_with_a_phone(self, user_id: UUID, organisation_id: UUID) -> bool:
        return user_id in holders_of(self._session, organisation_id, Permission.DEVICES_PAIR)


class SitesFromLocations:
    def __init__(self, locations: LocationQueries) -> None:
        self._locations = locations

    def organisation_of(self, actor: Actor, location_id: UUID) -> UUID:
        return self._locations.one(actor, location_id).organisation_id


class UnreadableVerifier(Exception):
    """An operator's error: the key that sealed it is missing from the ring."""


class SealedVerifierKeys:
    """AES-256-GCM, bound to its device so that a value copied to another row cannot be read."""

    def __init__(self, keys: KeyRing) -> None:
        self._current = keys.current
        self._ciphers = {
            version: AESGCM(HKDF(SHA256(), 32, None, b"device-verifier").derive(key))
            for version, key in keys.keys.items()
        }

    def new(self) -> Secret:
        return Secret(secrets.token_hex(VERIFIER_BYTES))

    def seal(self, device_id: UUID, secret: Secret) -> bytes:
        version, nonce = (
            self._current.to_bytes(VERSION_BYTES, "big"),
            secrets.token_bytes(NONCE_BYTES),
        )
        plain = bytes.fromhex(secret.reveal())
        sealed = self._ciphers[self._current].encrypt(nonce, plain, version + device_id.bytes)
        return version + nonce + sealed

    def open(self, device_id: UUID, sealed: bytes) -> Secret:
        version, rest = sealed[:VERSION_BYTES], sealed[VERSION_BYTES:]
        cipher = self._ciphers.get(int.from_bytes(version, "big"))
        if cipher is None:
            raise UnreadableVerifier("no key for this version")
        try:
            plain = cipher.decrypt(
                rest[:NONCE_BYTES], rest[NONCE_BYTES:], version + device_id.bytes
            )
        except InvalidTag:
            raise UnreadableVerifier("the stored value does not decrypt") from None
        return Secret(plain.hex())


def platform_public_key(secret: bytes) -> PublicKey:
    """Every grant batch is signed with the private half. A device keeps the key it was paired
    with, so replacing the secret means pairing every device again."""
    seed = HKDF(SHA256(), 32, None, b"platform-signing").derive(secret)
    return PublicKey(
        "ed25519", Ed25519PrivateKey.from_private_bytes(seed).public_key().public_bytes_raw()
    )
