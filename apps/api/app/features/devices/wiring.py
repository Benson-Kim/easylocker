from dataclasses import dataclass
from uuid import UUID

from sqlalchemy.orm import Session

from app.features.devices.adapters import (
    PeopleFromRoles,
    SealedVerifierKeys,
    SitesFromLocations,
    SqlDevices,
    platform_public_key,
)
from app.features.devices.commands import DeviceCommands, DeviceLogs, DeviceStatus, EndingWork
from app.features.devices.policy import DevicePolicy
from app.features.devices.queries import DeviceQueries
from app.features.locations.wiring import location_queries
from app.shared.scope import Scope
from app.shared.secret import Secret
from app.shared.settings import Settings
from app.shared.uow import UnitOfWork
from easylocker_rules import PublicKey


@dataclass(frozen=True)
class DeviceRegistry:
    """The feature's long-lived tools, built once when the application starts."""

    verifiers: SealedVerifierKeys
    platform_key: PublicKey

    def commands(self, uow: UnitOfWork) -> DeviceCommands:
        return DeviceCommands(
            uow.context,
            SqlDevices(uow.session),
            self.verifiers,
            SitesFromLocations(location_queries(uow.session)),
            PeopleFromRoles(uow.session),
            uow.audit,
            uow.outbox,
            DevicePolicy(),
        )

    def hold_active(self, uow: UnitOfWork, device_id: UUID) -> Secret | None:
        """What this device checks codes with. Its row stays locked until the transaction ends,
        so it cannot be revoked in between. None unless it is active."""
        devices = SqlDevices(uow.session)
        found = devices.lock(Scope.all_organisations(), [device_id]).get(device_id)
        if found is None or found.status is not DeviceStatus.ACTIVE:
            return None
        return self.verifiers.open(device_id, devices.sealed_verifier(device_id))


def build_registry(settings: Settings) -> DeviceRegistry:
    return DeviceRegistry(
        SealedVerifierKeys(settings.device_verifier_key_ring),
        platform_public_key(settings.platform_signing_secret),
    )


def ending_work(uow: UnitOfWork) -> EndingWork:
    people = PeopleFromRoles(uow.session)
    return EndingWork(uow.context, SqlDevices(uow.session), people, uow.audit, uow.outbox)


def device_queries(session: Session) -> DeviceQueries:
    return DeviceQueries(session, DevicePolicy())


def device_logs(uow: UnitOfWork) -> DeviceLogs:
    return DeviceLogs(SqlDevices(uow.session))
