import json
import logging
import secrets
import sys
from collections.abc import Collection, Iterable, Mapping, Sequence
from datetime import datetime, timedelta
from typing import Any, TextIO
from uuid import UUID

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.hashes import SHA256, Hash
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from sqlalchemy import ColumnElement, Select, and_, exists, func, select, true, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.features.access_grants.domain.batch import Algorithm, ArmedRecord, GrantBatch, HandOff
from app.features.access_grants.domain.grant import (
    AccessGrant,
    DeliveryMode,
    GrantLimits,
    GrantPurpose,
    GrantScope,
    GrantStatus,
    Validity,
)
from app.features.access_grants.domain.guess_guard import GuessLimits, RecentFailures
from app.features.access_grants.domain.holder import CodeHolder, HolderKind
from app.features.access_grants.domain.needs import OpenLeg, ParcelFacts
from app.features.access_grants.domain.sealing import CODE_DIGITS, ServerKey
from app.features.access_grants.domain.times import to_ms
from app.features.access_grants.ports import (
    CodeMessage,
    OpenGrant,
    RulesInForce,
    Stored,
    StoredBatch,
)
from app.features.access_grants.tables import (
    LIVE_STATUSES,
    AccessGrantRow,
    GrantBatchItemRow,
    GrantBatchRow,
    GrantRejectionRow,
)
from app.features.approvals.commands import ApprovalKind, ApprovalsInUse
from app.features.parcels.queries import hold_on, on_hold_among, parcel_labels, sealed_goods_of
from app.features.parcels.wiring import hold_parcel, parcels
from app.features.settings.queries import (
    CUSTODY_CLOCK_SKEW_MINUTES,
    GRANTS_HAND_ON_MINUTES,
    GRANTS_LOCATION_WRONG_TRIES,
    GRANTS_MAX_CODES,
    GRANTS_MAX_TRIES,
    GRANTS_OFFLINE_CAP_HOURS,
    GRANTS_ONLINE_CAP_HOURS,
    GRANTS_PARCEL_WRONG_TRIES,
    GRANTS_SECOND_PERSON_ABOVE_VALUE,
    GRANTS_SOURCE_WRONG_TRIES,
    GRANTS_WRONG_TRIES_WINDOW_MINUTES,
    PICKUP_MINIMUM_NOTICE_HOURS,
    SqlSettingValues,
)
from app.shared.errors import Conflict, Forbidden
from app.shared.keys import KeyRing
from app.shared.logs import log_event
from app.shared.scope import Scope
from app.shared.tenancy import within
from app.shared.uow import UnitOfWork
from app.shared.versioning import update_versioned
from easylocker_rules import ArmedGrant, CodeEntry, GrantTerms, Holder

logger = logging.getLogger(__name__)

NONCE_BYTES = 12
VERSION_BYTES = 4
KEY_ID_LENGTH = 32


class RandomCodes:
    def new_code(self) -> str:
        return f"{secrets.randbelow(10**CODE_DIGITS):0{CODE_DIGITS}d}"


class UnreadableCode(Exception):
    """The key it was encrypted with is gone, or the stored bytes were changed or moved."""


class GrantKeys:
    """One ring with versions, and from each version two unrelated keys: one checks codes, the
    other encrypts them. The version is stored with every grant, so an old key goes on working
    until the last grant made with it has expired."""

    def __init__(self, ring: KeyRing) -> None:
        self._current = ring.current
        self._checking = {
            str(version): ServerKey(str(version), _derived(key, b"access-grant-verifier"))
            for version, key in ring.keys.items()
        }
        self._ciphers = {
            version: AESGCM(_derived(key, b"access-grant-code"))
            for version, key in ring.keys.items()
        }

    @property
    def current(self) -> ServerKey:
        return self._checking[str(self._current)]

    def named(self, key_id: str) -> ServerKey:
        found = self._checking.get(key_id)
        if found is None:
            raise UnreadableCode("no key for this version")
        return found

    def seal(self, grant_id: UUID, entry: CodeEntry, phone: str | None) -> bytes:
        """Bound to its grant, so a ciphertext copied to another row cannot be read."""
        version = self._current.to_bytes(VERSION_BYTES, "big")
        nonce = secrets.token_bytes(NONCE_BYTES)
        plain = json.dumps([entry.code, entry.phone_suffix, phone]).encode()
        sealed = self._ciphers[self._current].encrypt(nonce, plain, version + grant_id.bytes)
        return version + nonce + sealed

    def open(self, grant_id: UUID, sealed: bytes) -> CodeEntry:
        code, suffix, _ = self._opened(grant_id, sealed)
        return CodeEntry(code, suffix)

    def phone_of(self, grant_id: UUID, sealed: bytes) -> str | None:
        return self._opened(grant_id, sealed)[2]

    def _opened(self, grant_id: UUID, sealed: bytes) -> tuple[str, str | None, str | None]:
        version, rest = sealed[:VERSION_BYTES], sealed[VERSION_BYTES:]
        cipher = self._ciphers.get(int.from_bytes(version, "big"))
        if cipher is None:
            raise UnreadableCode("no key for this version")
        try:
            plain = cipher.decrypt(rest[:NONCE_BYTES], rest[NONCE_BYTES:], version + grant_id.bytes)
        except InvalidTag:
            raise UnreadableCode("the stored value does not decrypt") from None
        code, suffix, phone = json.loads(plain)
        return code, suffix, phone


def _derived(key: bytes, use: bytes) -> bytes:
    return HKDF(SHA256(), 32, None, use).derive(key)


class PlatformSigner:
    """The platform's one key for what it sends to devices. They learn its public half when they
    are paired, so it is derived exactly as the device registry derives it."""

    alg: Algorithm = "ed25519"

    def __init__(self, secret: bytes) -> None:
        self._key = Ed25519PrivateKey.from_private_bytes(_derived(secret, b"platform-signing"))
        digest = Hash(SHA256())
        digest.update(self._key.public_key().public_bytes_raw())
        self.key_id = digest.finalize().hex()[:KEY_ID_LENGTH]

    def sign(self, message: bytes) -> str:
        return self._key.sign(message).hex()


class SqlAccessGrants:
    def __init__(self, session: Session, now: datetime) -> None:
        self._session = session
        self._now = now

    def parcel_of(self, grant_id: UUID) -> UUID | None:
        one = AccessGrantRow.id == grant_id
        return self._session.scalars(
            within(select(AccessGrantRow.parcel_id), AccessGrantRow, one)
        ).one_or_none()

    def find(self, grant_id: UUID) -> Stored | None:
        return next(iter(self.find_all([grant_id])), None)

    def find_all(self, grant_ids: Collection[UUID]) -> Sequence[Stored]:
        return self._locked(AccessGrantRow.id.in_(grant_ids)) if grant_ids else []

    def live_of_parcel(self, parcel_id: UUID) -> Sequence[Stored]:
        return self._locked(
            and_(AccessGrantRow.parcel_id == parcel_id, AccessGrantRow.status.in_(LIVE_STATUSES))
        )

    def latest(self, scope: GrantScope) -> Stored | None:
        same = and_(
            AccessGrantRow.parcel_id == scope.parcel_id,
            AccessGrantRow.purpose == scope.purpose.value,
            AccessGrantRow.leg_id.is_not_distinct_from(scope.leg_id),
        )
        newest = self._session.scalar(
            within(select(AccessGrantRow.id), AccessGrantRow, same)
            .order_by(
                AccessGrantRow.status.in_(LIVE_STATUSES).desc(),
                AccessGrantRow.created_at.desc(),
                AccessGrantRow.generation.desc(),
            )
            .limit(1)
        )
        return self.find(newest) if newest else None

    def codes_tried(self, scope: GrantScope) -> int:
        same = and_(
            AccessGrantRow.parcel_id == scope.parcel_id,
            AccessGrantRow.purpose == scope.purpose.value,
            AccessGrantRow.leg_id.is_not_distinct_from(scope.leg_id),
        )
        used = AccessGrantRow.status == GrantStatus.CONSUMED.value
        last_use = within(select(func.max(AccessGrantRow.created_at)), AccessGrantRow, same)
        since = self._session.scalar(last_use.where(used))
        tried = within(select(func.count()).select_from(AccessGrantRow), AccessGrantRow, same)
        tried = tried.where(AccessGrantRow.attempts > 0, ~used)
        if since is not None:
            tried = tried.where(AccessGrantRow.created_at >= since)
        return self._session.scalar(tried) or 0

    def live_on(self, device_id: UUID) -> Sequence[Stored]:
        """Also those the device was told to forget: whoever has it may have copied them."""
        return self._locked(and_(AccessGrantRow.status.in_(LIVE_STATUSES), _was_sent_to(device_id)))

    def held_by(self, device_id: UUID) -> Collection[UUID]:
        live = AccessGrantRow.status.in_(LIVE_STATUSES)
        return self._session.scalars(self._held(device_id, live)).all()

    def closed_on(self, device_id: UUID, limit: int) -> Sequence[UUID]:
        closed = self._held(device_id, AccessGrantRow.status.not_in(LIVE_STATUSES))
        return self._session.scalars(closed.order_by(AccessGrantRow.id).limit(limit)).all()

    def _held(self, device_id: UUID, status: ColumnElement[bool]) -> Select[tuple[UUID]]:
        statement = select(AccessGrantRow.id).join(
            GrantBatchItemRow, GrantBatchItemRow.access_grant_id == AccessGrantRow.id
        )
        held = and_(
            GrantBatchItemRow.device_id == device_id,
            GrantBatchItemRow.action == "arm",
            GrantBatchItemRow.forgotten_at.is_(None),
        )
        return within(within(statement, AccessGrantRow, status), GrantBatchItemRow, held)

    def open_for(self, parcel_ids: Collection[UUID]) -> Sequence[OpenGrant]:
        row = AccessGrantRow
        opens = and_(
            row.parcel_id.in_(parcel_ids),
            row.status.in_(LIVE_STATUSES),
            row.delivery_mode == DeliveryMode.OFFLINE.value,
            row.expires_at > self._now,
        )
        return [
            OpenGrant(found.id, _scope(found))
            for found in self._session.scalars(within(select(row), row, opens))
        ]

    def overdue(self, now: datetime, limit: int) -> Sequence[UUID]:
        due = and_(AccessGrantRow.status.in_(LIVE_STATUSES), AccessGrantRow.expires_at <= now)
        statement = within(select(AccessGrantRow.id), AccessGrantRow, due)
        return self._session.scalars(
            statement.order_by(AccessGrantRow.expires_at).limit(limit)
        ).all()

    def add(self, grant: AccessGrant, holder: CodeHolder, sealed_code: bytes) -> None:
        scope, terms = grant.scope, grant.sealed.terms
        self._session.add(
            AccessGrantRow(
                id=grant.id,
                version=1,
                parcel_id=scope.parcel_id,
                leg_id=scope.leg_id,
                purpose=scope.purpose.value,
                delivery_mode=scope.delivery_mode.value,
                bound_rider_id=scope.bound_rider_id,
                holder_kind=holder.kind.value,
                holder_id=holder.id,
                code_ciphertext=sealed_code,
                verifier=bytes.fromhex(grant.sealed.verifier),
                server_key_id=grant.server_key_id,
                attempt_limit=terms.attempt_limit,
                generation=grant.generation,
                not_before=grant.validity.not_before,
                expires_at=grant.validity.expires_at,
                created_at=self._now,
                updated_at=self._now,
                **_changing_columns(grant),
            )
        )
        self._session.flush()

    def bundle(self, grant_id: UUID, bundle: UUID) -> None:
        row = AccessGrantRow
        self._session.execute(
            within(update(row), row, row.id == grant_id)
            .values(bundle_id=bundle, announced_at=self._now)
            .execution_options(synchronize_session=False)
        )

    def in_bundle(self, bundle: UUID) -> Collection[UUID]:
        row = AccessGrantRow
        return self._session.scalars(
            within(select(row.id), row, row.bundle_id == bundle).order_by(row.id)
        ).all()

    def announce(self, grant_id: UUID) -> bool:
        row = AccessGrantRow
        first = and_(row.id == grant_id, row.announced_at.is_(None))
        told = self._session.execute(
            within(update(row), row, first)
            .values(announced_at=self._now)
            .returning(row.id)
            .execution_options(synchronize_session=False)
        )
        return told.first() is not None

    def take_back_announcement(self, grant_id: UUID) -> None:
        one = AccessGrantRow.id == grant_id
        self._session.execute(
            within(update(AccessGrantRow), AccessGrantRow, one)
            .values(announced_at=None)
            .execution_options(synchronize_session=False)
        )

    def save(self, stored: Stored) -> int:
        grant, version = stored.grant, stored.version + 1
        changed = {**_changing_columns(grant), "updated_at": self._now}
        if not grant.is_live:
            changed["code_ciphertext"] = None
        update_versioned(
            self._session,
            AccessGrantRow,
            grant.id,
            reach=AccessGrantRow.id == grant.id,
            expected_version=stored.version,
            new_version=version,
            values=changed,
        )
        for device_id, sequence in grant.last_rejection_by_device.items():
            self._remember_rejection(grant.id, device_id, sequence)
        return version

    def _remember_rejection(self, grant_id: UUID, device_id: UUID, sequence: int) -> None:
        item = and_(
            GrantBatchItemRow.access_grant_id == grant_id,
            GrantBatchItemRow.device_id == device_id,
            GrantBatchItemRow.action == "arm",
        )
        self._session.execute(
            within(update(GrantBatchItemRow), GrantBatchItemRow, item)
            .values(last_rejection_sequence=sequence)
            .execution_options(synchronize_session=False)
        )

    def sealed_code(self, grant_id: UUID) -> bytes | None:
        one = AccessGrantRow.id == grant_id
        return self._session.scalars(
            within(select(AccessGrantRow.code_ciphertext), AccessGrantRow, one)
        ).one_or_none()

    def _locked(self, condition: ColumnElement[bool]) -> Sequence[Stored]:
        statement = within(select(AccessGrantRow), AccessGrantRow, condition)
        rows = self._session.scalars(
            within(statement, GrantBatchItemRow, true())
            .order_by(AccessGrantRow.generation, AccessGrantRow.id)
            .with_for_update(of=AccessGrantRow)
            .execution_options(populate_existing=True)
        ).all()
        armed = _items_by_grant(self._armed_items([row.id for row in rows]))
        return [to_stored(row, armed.get(row.id, [])) for row in rows]

    def _armed_items(self, grant_ids: Collection[UUID]) -> Iterable[GrantBatchItemRow]:
        if not grant_ids:
            return []
        arms = and_(
            GrantBatchItemRow.access_grant_id.in_(grant_ids), GrantBatchItemRow.action == "arm"
        )
        return self._session.scalars(
            within(select(GrantBatchItemRow), GrantBatchItemRow, arms)
            .order_by(GrantBatchItemRow.forgotten_at)
            .execution_options(populate_existing=True)
        )


def _was_sent_to(device_id: UUID) -> ColumnElement[bool]:
    return exists().where(
        GrantBatchItemRow.access_grant_id == AccessGrantRow.id,
        GrantBatchItemRow.device_id == device_id,
        GrantBatchItemRow.action == "arm",
    )


def _items_by_grant(items: Iterable[GrantBatchItemRow]) -> dict[UUID, list[GrantBatchItemRow]]:
    found: dict[UUID, list[GrantBatchItemRow]] = {}
    for item in items:
        found.setdefault(item.access_grant_id, []).append(item)
    return found


def _changing_columns(grant: AccessGrant) -> dict[str, Any]:
    return {
        "status": grant.status.value,
        "attempts": grant.attempts,
        "replaced_by": grant.replaced_by,
        "consumed_at": grant.consumed_at,
        "consumed_handover_id": grant.consumed_handover_id,
        "custody_event_due": grant.custody_event_due,
        "locked_at": grant.locked_at,
        "revoked_at": grant.revoked_at,
    }


def _scope(row: AccessGrantRow) -> GrantScope:
    return GrantScope(
        row.parcel_id,
        GrantPurpose(row.purpose),
        DeliveryMode(row.delivery_mode),
        row.leg_id,
        row.bound_rider_id,
    )


def to_grant(row: AccessGrantRow, armed: Iterable[GrantBatchItemRow] = ()) -> AccessGrant:
    items = list(armed)
    return AccessGrant(
        id=row.id,
        scope=_scope(row),
        validity=Validity(row.not_before, row.expires_at),
        sealed=ArmedGrant(
            GrantTerms(
                str(row.id), to_ms(row.not_before), to_ms(row.expires_at), row.attempt_limit
            ),
            row.verifier.hex(),
        ),
        server_key_id=row.server_key_id,
        generation=row.generation,
        status=GrantStatus(row.status),
        attempts=row.attempts,
        acknowledged_by_device={item.device_id: item.acknowledged_at is not None for item in items},
        last_rejection_by_device={
            item.device_id: item.last_rejection_sequence
            for item in items
            if item.last_rejection_sequence is not None
        },
        consumed_handover_id=row.consumed_handover_id,
        consumed_at=row.consumed_at,
        custody_event_due=row.custody_event_due,
        locked_at=row.locked_at,
        revoked_at=row.revoked_at,
        replaced_by=row.replaced_by,
    )


def to_stored(row: AccessGrantRow, armed: Iterable[GrantBatchItemRow]) -> Stored:
    holder = CodeHolder(HolderKind(row.holder_kind), row.holder_id)
    return Stored(to_grant(row, armed), holder, row.version)


class SqlRejections:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(
        self, grant: AccessGrant, *, location_id: UUID | None, source_id: UUID, at: datetime
    ) -> None:
        self._session.add(
            GrantRejectionRow(
                access_grant_id=grant.id,
                parcel_id=grant.scope.parcel_id,
                location_id=location_id,
                source_id=source_id,
                created_at=at,
            )
        )
        self._session.flush()

    def recent(
        self, *, parcel_id: UUID, location_id: UUID | None, source_id: UUID, since: datetime
    ) -> RecentFailures:
        return RecentFailures(
            parcel=self._count(GrantRejectionRow.parcel_id == parcel_id, since),
            location=self._count(GrantRejectionRow.location_id == location_id, since)
            if location_id
            else 0,
            source=self._count(GrantRejectionRow.source_id == source_id, since),
        )

    def _count(self, condition: ColumnElement[bool], since: datetime) -> int:
        statement = within(
            select(func.count()).select_from(GrantRejectionRow),
            GrantRejectionRow,
            and_(condition, GrantRejectionRow.created_at > since),
        )
        return self._session.scalar(statement) or 0


class SqlGrantBatches:
    def __init__(self, session: Session) -> None:
        self._session = session

    def last_sequence(self, device_id: UUID) -> int:
        statement = within(
            select(func.max(GrantBatchRow.sequence)),
            GrantBatchRow,
            GrantBatchRow.device_id == device_id,
        )
        return self._session.scalar(statement) or 0

    def add(self, batch: StoredBatch, sent_at: datetime) -> None:
        content = batch.batch
        row = GrantBatchRow(
            device_id=content.device_id,
            sequence=content.sequence,
            key_id=batch.key_id,
            signature=bytes.fromhex(batch.signature),
            sent_at=sent_at,
        )
        try:
            with self._session.begin_nested():
                self._session.add(row)
        except IntegrityError:
            raise Conflict(
                "Another message to this device was just sent.", code="batch_number_taken"
            ) from None
        self._forget(content.device_id, content.revoke, sent_at)
        self._session.add_all(_arm_item(row, record) for record in content.arm)
        self._session.add_all(
            GrantBatchItemRow(
                grant_batch_id=row.id,
                device_id=row.device_id,
                access_grant_id=grant_id,
                action="revoke",
            )
            for grant_id in content.revoke
        )
        self._session.flush()

    def _forget(self, device_id: UUID, grant_ids: Collection[UUID], at: datetime) -> None:
        held = and_(
            GrantBatchItemRow.device_id == device_id,
            GrantBatchItemRow.access_grant_id.in_(grant_ids),
            GrantBatchItemRow.action == "arm",
            GrantBatchItemRow.forgotten_at.is_(None),
        )
        self._session.execute(
            within(update(GrantBatchItemRow), GrantBatchItemRow, held)
            .values(forgotten_at=at)
            .execution_options(synchronize_session=False)
        )

    def after(self, device_id: UUID, number: int, limit: int) -> Sequence[StoredBatch]:
        waiting = and_(GrantBatchRow.device_id == device_id, GrantBatchRow.sequence > number)
        rows = self._session.scalars(
            within(select(GrantBatchRow), GrantBatchRow, waiting)
            .order_by(GrantBatchRow.sequence)
            .limit(limit)
        ).all()
        items = self._items_of([row.id for row in rows])
        grants = self._grants_of([item.access_grant_id for item in items])
        return [
            _to_batch(row, [item for item in items if item.grant_batch_id == row.id], grants)
            for row in rows
        ]

    def acknowledge(self, device_id: UUID, through: int, at: datetime) -> Sequence[UUID]:
        waiting = and_(
            GrantBatchRow.device_id == device_id,
            GrantBatchRow.sequence <= through,
            GrantBatchRow.acknowledged_at.is_(None),
        )
        batches = self._session.scalars(
            within(update(GrantBatchRow), GrantBatchRow, waiting)
            .values(acknowledged_at=at)
            .returning(GrantBatchRow.id)
            .execution_options(synchronize_session=False)
        ).all()
        if not batches:
            return []
        items = self._session.execute(
            within(
                update(GrantBatchItemRow),
                GrantBatchItemRow,
                GrantBatchItemRow.grant_batch_id.in_(batches),
            )
            .values(acknowledged_at=at)
            .returning(GrantBatchItemRow.access_grant_id, GrantBatchItemRow.action)
            .execution_options(synchronize_session=False)
        )
        return [grant_id for grant_id, action in items if action == "arm"]

    def _items_of(self, batch_ids: Collection[UUID]) -> Sequence[GrantBatchItemRow]:
        return self._session.scalars(
            within(
                select(GrantBatchItemRow),
                GrantBatchItemRow,
                GrantBatchItemRow.grant_batch_id.in_(batch_ids),
            )
        ).all()

    def _grants_of(self, grant_ids: Collection[UUID]) -> dict[UUID, AccessGrant]:
        rows = self._session.scalars(
            within(select(AccessGrantRow), AccessGrantRow, AccessGrantRow.id.in_(grant_ids))
        )
        return {row.id: to_grant(row) for row in rows}


def _arm_item(row: GrantBatchRow, record: ArmedRecord) -> GrantBatchItemRow:
    hand_off = record.hand_off
    return GrantBatchItemRow(
        grant_batch_id=row.id,
        device_id=row.device_id,
        access_grant_id=record.grant.id,
        action="arm",
        verifier=bytes.fromhex(record.verifier),
        handover_id=hand_off.handover_id,
        from_kind=hand_off.from_holder.kind,
        from_id=UUID(hand_off.from_holder.id),
        to_kind=hand_off.to_holder.kind,
        to_id=UUID(hand_off.to_holder.id),
        compartment_id=hand_off.compartment_id,
    )


def _to_batch(
    row: GrantBatchRow, items: Sequence[GrantBatchItemRow], grants: dict[UUID, AccessGrant]
) -> StoredBatch:
    batch = GrantBatch(
        row.device_id,
        row.sequence,
        tuple(_to_record(item, grants) for item in items if item.action == "arm"),
        tuple(item.access_grant_id for item in items if item.action == "revoke"),
    )
    return StoredBatch(batch, row.signature.hex(), PlatformSigner.alg, row.key_id)


def _to_record(item: Any, grants: dict[UUID, AccessGrant]) -> ArmedRecord:
    """The columns are all filled for an arm item, which a constraint checks."""
    return ArmedRecord(
        grants[item.access_grant_id],
        HandOff(
            item.handover_id,
            Holder(item.from_kind, str(item.from_id)),
            Holder(item.to_kind, str(item.to_id)),
            item.compartment_id,
        ),
        item.verifier.hex(),
    )


class BookedParcels:
    def __init__(self, uow: UnitOfWork) -> None:
        self._uow = uow
        self._parcels = parcels(uow)

    def lock(self, reach: Scope, parcel_id: UUID) -> ParcelFacts | None:
        found = self._parcels.get_owned(reach, parcel_id)
        return _facts(found.record, is_on_hold=found.is_on_hold) if found else None

    def is_owned(self, reach: Scope, parcel_id: UUID) -> bool:
        return self._parcels.is_owned(reach, parcel_id)

    def leave_time_to_collect(self, parcel_id: UUID) -> None:
        held = hold_parcel(self._uow, parcel_id)
        if held is not None:
            now = self._uow.context.now()
            values = SqlSettingValues(self._uow.session)
            held.leave_time_to_collect(
                timedelta(hours=values.value(PICKUP_MINIMUM_NOTICE_HOURS, now))
            )


class HoldsNow:
    def __init__(self, session: Session) -> None:
        self._session = session

    def is_on_hold(self, parcel_id: UUID) -> bool:
        return hold_on(self._session, parcel_id) is not None


class ParcelsOfHolder:
    def __init__(self, uow: UnitOfWork) -> None:
        self._session = uow.session
        self._parcels = parcels(uow)

    def page(self, holder: Holder, after: UUID | None, limit: int) -> Sequence[ParcelFacts]:
        records = self._parcels.concerning(holder, after, limit)
        on_hold = on_hold_among(self._session, [UUID(record.id) for record in records])
        return [_facts(record, is_on_hold=UUID(record.id) in on_hold) for record in records]

    def tracking_numbers(self, parcel_ids: Collection[UUID]) -> Mapping[UUID, str]:
        labels = parcel_labels(self._session, Scope.all_organisations(), parcel_ids)
        return {parcel_id: label.tracking_number for parcel_id, label in labels.items()}

    def sealed_goods(self, parcel_ids: Collection[UUID]) -> Mapping[UUID, str]:
        return dict(sealed_goods_of(self._session, parcel_ids))


def _facts(record: Any, *, is_on_hold: bool) -> ParcelFacts:
    declared, end = record.contents.declared_value, record.destination
    return ParcelFacts(
        id=UUID(record.id),
        seller_id=UUID(record.seller_organisation_id),
        status=record.status,
        held_by=record.holder,
        goes_to_locker=end.kind == "LOCKER",
        point_id=UUID(end.location_id) if end.kind == "POINT" else None,
        pays_on_delivery=not record.expected_on_delivery.is_zero,
        open_legs=tuple(
            OpenLeg(
                UUID(leg.id),
                leg.kind,
                UUID(leg.carrier.rider_id) if leg.carrier and leg.carrier.rider_id else None,
            )
            for leg in record.route.open_legs
        ),
        phone=record.recipient.phone.e164,
        declared_value=declared.amount if declared else None,
        is_on_hold=is_on_hold,
    )


class RulesFromSettings:
    def __init__(self, values: SqlSettingValues) -> None:
        self._values = values

    def at(self, moment: datetime) -> RulesInForce:
        value = self._values.value
        return RulesInForce(
            limits=GrantLimits(
                online_cap=timedelta(hours=value(GRANTS_ONLINE_CAP_HOURS, moment)),
                offline_cap=timedelta(hours=value(GRANTS_OFFLINE_CAP_HOURS, moment)),
                attempt_limit=value(GRANTS_MAX_TRIES, moment),
                max_codes=value(GRANTS_MAX_CODES, moment),
            ),
            guesses=GuessLimits(
                parcel=value(GRANTS_PARCEL_WRONG_TRIES, moment),
                location=value(GRANTS_LOCATION_WRONG_TRIES, moment),
                source=value(GRANTS_SOURCE_WRONG_TRIES, moment),
            ),
            guess_window=timedelta(minutes=value(GRANTS_WRONG_TRIES_WINDOW_MINUTES, moment)),
            hand_on_within=timedelta(minutes=value(GRANTS_HAND_ON_MINUTES, moment)),
            clock_skew=timedelta(minutes=value(CUSTODY_CLOCK_SKEW_MINUTES, moment)),
            second_person_above=value(GRANTS_SECOND_PERSON_ABOVE_VALUE, moment),
        )


class ApprovedByTwo:
    def __init__(self, approvals: ApprovalsInUse) -> None:
        self._approvals = approvals

    def require(self, approval_id: UUID, grant_id: UUID, person_id: UUID) -> None:
        people = self._approvals.use(approval_id, ApprovalKind.EXTRA_CODE, grant_id)
        if person_id not in people:
            raise Forbidden(
                "One of the two who approved this has to do it.", code="not_an_approver"
            )


class ConsoleCodeNotifier:
    """For development. The code is written only to a terminal someone is looking at. When the
    output goes to a file or a collector it is a log, and the code is left out."""

    def __init__(self, terminal: TextIO | None = None) -> None:
        self._terminal = terminal or sys.stdout

    def send(self, message: CodeMessage, *, message_id: UUID, timeout: timedelta) -> None:
        shown = self._terminal.isatty()
        if shown:
            self._terminal.write(
                f"To {message.holder.kind.value} {message.holder.id}: your code to"
                f" {message.purpose.value} parcel {message.parcel_id} is"
                f" {message.code.reveal()}. It works until {message.expires_at:%d %b %H:%M} UTC.\n"
            )
            self._terminal.flush()
        log_event(
            logger,
            logging.INFO,
            "access_grant_message.printed" if shown else "access_grant_message.not_shown",
            message_id=str(message_id),
        )

    def tell_locked(self, parcel_id: UUID, *, message_id: UUID, timeout: timedelta) -> None:
        log_event(
            logger,
            logging.INFO,
            "access_grant_message.locked",
            message_id=str(message_id),
            parcel_id=str(parcel_id),
        )
