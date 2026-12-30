from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.features.devices.adapters import (
    SealedVerifierKeys,
    SitesFromLocations,
    SqlDevices,
    platform_public_key,
)
from app.features.devices.commands import DeviceCommands, DeviceLogs
from app.features.devices.policy import DevicePolicy
from app.features.devices.queries import DeviceQueries
from app.features.locations.wiring import location_queries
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
            uow.audit,
            uow.outbox,
            DevicePolicy(),
        )


def build_registry(settings: Settings) -> DeviceRegistry:
    return DeviceRegistry(
        SealedVerifierKeys(settings.device_verifier_key_ring),
        platform_public_key(settings.platform_signing_secret),
    )


def device_queries(session: Session) -> DeviceQueries:
    return DeviceQueries(session, DevicePolicy())


def device_logs(uow: UnitOfWork) -> DeviceLogs:
    return DeviceLogs(SqlDevices(uow.session))
