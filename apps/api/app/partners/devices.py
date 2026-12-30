"""Joins the codes that are sent to devices to the registry of devices and to what was paid."""

from collections.abc import Collection
from uuid import UUID

from sqlalchemy.orm import Session

from app.features.access_grants.ports import Colleague, DeviceStanding
from app.features.devices.commands import (
    Device,
    DeviceKind,
    DeviceStatus,
    Purpose,
    SuspensionReason,
)
from app.features.devices.queries import DeviceSignatures, KnownDevices
from app.features.devices.wiring import DeviceRegistry
from app.features.identity.queries import rider_with_phone
from app.features.locations.queries import is_in_fault
from app.features.pay_on_delivery.queries import payments_of
from app.shared.request_context import Actor
from app.shared.uow import UnitOfWork
from easylocker_rules import Holder

CHECKS_CODES = frozenset({DeviceKind.FIELD_PHONE, DeviceKind.DESK})
GONE_FROM_ITS_HOLDER = frozenset(
    {SuspensionReason.LOST, SuspensionReason.STOLEN, SuspensionReason.THEFT}
)
RELEASED = frozenset({"CONFIRMED", "WAIVED"})


def sender_of(session: Session, device_id: UUID, body: bytes, signature: str) -> Actor | None:
    return DeviceSignatures(session).sender(device_id, Purpose.GRANTS, body, signature)


def asks_what_is_paid(
    session: Session, device_id: UUID, body: bytes, signature: str
) -> Actor | None:
    return DeviceSignatures(session).sender(device_id, Purpose.PAY_TO, body, signature)


def asks_to_hand_on(session: Session, device_id: UUID, body: bytes, signature: str) -> Actor | None:
    return DeviceSignatures(session).sender(device_id, Purpose.HAND_ON, body, signature)


class ColleaguesOfRiders:
    def __init__(self, session: Session) -> None:
        self._session = session

    def giver(self, device_id: UUID) -> Holder | None:
        holder = speaks_for(self._session, device_id)
        return holder if holder is not None and holder.kind == "RIDER" else None

    def find(self, device_id: UUID, phone: str) -> Colleague | None:
        device = KnownDevices(self._session).find([device_id])[device_id]
        found = rider_with_phone(self._session, device.owner.organisation_id, phone)
        return Colleague(found[0], found[1]) if found else None


def speaks_for(session: Session, device_id: UUID) -> Holder | None:
    device = KnownDevices(session).find([device_id])[device_id]
    return _hands_over_for(session, device) if device.status is DeviceStatus.ACTIVE else None


class RegisteredDevices:
    def __init__(self, registry: DeviceRegistry, uow: UnitOfWork) -> None:
        self._registry = registry
        self._uow = uow

    def lock_active(self, device_id: UUID) -> bytes | None:
        secret = self._registry.hold_active(self._uow, device_id)
        return bytes.fromhex(secret.reveal()) if secret else None

    def standing_of(self, device_id: UUID) -> DeviceStanding:
        device = KnownDevices(self._uow.session).find([device_id])[device_id]
        return DeviceStanding(device.status.value, _hands_over_for(self._uow.session, device))


def _hands_over_for(session: Session, device: Device) -> Holder | None:
    """Nobody at a place in fault checks codes, so its phones forget them until it is cleared. A
    phone that is lost or stolen speaks for nobody."""
    holder = _speaks_for(device)
    if device.suspension and device.suspension.reason in GONE_FROM_ITS_HOLDER:
        return None
    if holder is not None and holder.kind == "LOCATION" and is_in_fault(session, UUID(holder.id)):
        return None
    return holder


def _speaks_for(device: Device) -> Holder | None:
    """A locker's controller checks codes for its compartments, and none is fitted yet."""
    owner = device.owner
    if device.kind not in CHECKS_CODES:
        return None
    if owner.user_id is not None:
        return Holder("RIDER", str(owner.user_id))
    return Holder("LOCATION", str(owner.location_id))


class AnsweredBySellers:
    def __init__(self, session: Session) -> None:
        self._session = session

    def among(self, parcel_ids: Collection[UUID]) -> Collection[UUID]:
        if not parcel_ids:
            return ()
        found = payments_of(self._session, parcel_ids)
        return {
            parcel_id for parcel_id, payment in found.items() if payment.status.value in RELEASED
        }
