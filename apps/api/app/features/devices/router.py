from collections.abc import Callable
from datetime import datetime, timedelta
from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Header, Query, Request
from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel

from app.features.devices.commands import DeviceCommands, OldDevice, PairDevice, SignedRequest
from app.features.devices.domain import (
    DeviceKey,
    DeviceKind,
    DeviceStatus,
    KeyProtection,
    RevocationReason,
    SuspensionReason,
)
from app.features.devices.queries import DeviceFilter
from app.features.devices.wiring import DeviceRegistry, device_queries
from app.shared.access import Permission
from app.shared.errors import ValidationFailed
from app.shared.http.access import requires
from app.shared.http.dependencies import Paging, RawBody, RequestModel
from app.shared.http.reads import SignedInReads
from app.shared.http.views import ReadView
from app.shared.http.writes import Latest, Replay, SignedInWrites, Writes, replays
from app.shared.ports import Subject
from app.shared.uow import UnitOfWork
from easylocker_rules import InvalidRuleInputError, PublicKey

router = APIRouter(prefix="/devices", tags=["devices"])

MANAGES = [requires(Permission.DEVICES_MANAGE)]
Version = Annotated[int, Field(ge=1, le=2_147_483_646, strict=True)]
Sequence = Annotated[int, Field(ge=0, le=2**53 - 1, strict=True)]
Label = Annotated[str, Field(min_length=1, max_length=100)]
AlgorithmName = Literal["ed25519", "p256"]


def get_registry(request: Request) -> DeviceRegistry:
    registry: DeviceRegistry = request.app.state.devices
    return registry


Registry = Annotated[DeviceRegistry, Depends(get_registry)]


class DeviceModel(RequestModel):
    """Pairing speaks the field app's own names, which are in camel case."""

    model_config = ConfigDict(alias_generator=to_camel)


class KeyModel(DeviceModel):
    alg: AlgorithmName
    public_key: Annotated[str, Field(pattern=r"^([0-9a-f]{64}|[0-9a-f]{130})$")]

    def to_rule(self) -> PublicKey:
        try:
            return PublicKey.from_hex(self.alg, self.public_key)
        except InvalidRuleInputError:
            raise ValidationFailed("This is not a usable public key.", code="bad_key") from None


class OldDeviceModel(DeviceModel):
    device_id: UUID
    key_id: Annotated[str, Field(pattern=r"^[0-9a-f]{32}$")]
    alg: AlgorithmName
    reason: Literal["KEY_LOST"]
    last_sequence: Annotated[
        Sequence | None, Field(description="Null when the old log is gone as well.")
    ]


class Pairing(DeviceModel):
    key: KeyModel
    claimed_protection: KeyProtection
    replaces: OldDeviceModel | None
    kind: DeviceKind = DeviceKind.FIELD_PHONE
    location_id: Annotated[
        UUID | None, Field(description="The device speaks for this location, not for the person.")
    ] = None
    app_version: Label | None = None
    model: Label | None = None

    def to_command(self) -> PairDevice:
        old = self.replaces
        return PairDevice(
            kind=self.kind,
            key=DeviceKey(self.key.to_rule(), self.claimed_protection),
            location_id=self.location_id,
            replaces=OldDevice(old.device_id, old.key_id, old.alg, old.last_sequence)
            if old
            else None,
            app_version=self.app_version,
            model=self.model,
        )


class PlatformKey(BaseModel):
    alg: AlgorithmName
    publicKey: str


class Registration(BaseModel):
    """Exactly what the field app expects, so nothing may be added here."""

    deviceId: UUID
    platformKey: PlatformKey
    verifierKey: str


class DeviceItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    version: int
    kind: DeviceKind
    status: DeviceStatus
    organisation_id: UUID
    user_id: UUID | None
    location_id: UUID | None
    algorithm: AlgorithmName
    claimed_protection: KeyProtection
    verified_protection: KeyProtection | None
    app_version: str | None
    model: str | None
    last_contact_at: datetime | None
    battery_pct: int | None
    last_sequence: int = Field(description="The highest event number held.")
    acknowledged_through: int = Field(
        description="Every number up to it is held. Lower than last_sequence when one is missing."
    )
    replaces_device_id: UUID | None
    revoked_at: datetime | None
    revocation_reason: RevocationReason | None
    revoked_at_sequence: int | None
    suspended_at: datetime | None
    suspension_reason: SuspensionReason | None
    suspension_note: str | None
    suspended_by: UUID | None = Field(description="Null when the server did it.")
    flagged_at: datetime | None
    flag_reason: str | None
    created_at: datetime


class DeviceView(DeviceItem, ReadView):
    pass


class DevicePageView(ReadView):
    model_config = ConfigDict(from_attributes=True)

    items: list[DeviceItem]
    next_cursor: str | None


class DeviceStep(RequestModel):
    version: Version


class SuspendDevice(DeviceStep):
    reason: Literal["LOST", "STOLEN", "THEFT", "WRONG_RECORDS", "COMPLAINT", "SAFETY", "OTHER"]
    note: Annotated[
        str,
        Field(min_length=1, max_length=500, description="What happened. The person can ask."),
    ]


class RevokeDevice(DeviceStep):
    reason: Literal["REPORTED_LOST", "RETIRED", "COMPROMISED"]
    after_sequence: Annotated[
        Sequence | None,
        Field(description="Events after this number go to review. By default the last one held."),
    ] = None


@router.post(
    "",
    status_code=201,
    response_model=Registration,
    dependencies=[requires(Permission.DEVICES_PAIR)],
)
@replays(Replay.rebuilt(lambda paired: {"id": str(paired["deviceId"])}))
def pair_device(
    sent: Pairing,
    body: RawBody,
    writes: SignedInWrites,
    registry: Registry,
    device_signature: Annotated[str, Header(pattern=r"^[0-9a-f]{128}$")],
) -> Any:
    """Registers a device key. The request is signed with that key, and the same key sent again by
    the same person returns the same device. The first device of a person or location works at
    once. Any other one, and every replacement, waits until someone else approves it."""
    command = sent.to_command()
    request = SignedRequest(body, device_signature)

    def answer(paired: Any) -> dict[str, Any]:
        platform = registry.platform_key
        return {
            "deviceId": paired.device_id,
            "platformKey": {"alg": platform.alg, "publicKey": platform.raw.hex()},
            "verifierKey": paired.verifier.reveal(),
        }

    return writes.run(
        lambda uow: answer(registry.commands(uow).pair(command, request)),
        permit=lambda uow: registry.commands(uow).permit_pairing(),
        view=Registration,
        status_code=201,
        reload=lambda uow, kept: answer(registry.commands(uow).registration_of(UUID(kept["id"]))),
    )


@router.get("", response_model=DevicePageView, dependencies=[requires(Permission.DEVICES_READ)])
def list_devices(
    reads: SignedInReads,
    paging: Paging,
    kind: DeviceKind | None = None,
    status: DeviceStatus | None = None,
    flagged: bool = False,
    silent_hours: Annotated[
        int | None, Query(ge=1, le=24 * 90, description="Active, but not heard from for so long.")
    ] = None,
) -> Any:
    actor = reads.context.actor
    since = reads.context.now() - timedelta(hours=silent_hours) if silent_hours else None
    wanted = DeviceFilter(kind, status, flagged, since)
    return reads.run(lambda db: device_queries(db).page(actor, wanted, paging), view=DevicePageView)


@router.get(
    "/{device_id}", response_model=DeviceView, dependencies=[requires(Permission.DEVICES_READ)]
)
def read_device(device_id: UUID, reads: SignedInReads) -> Any:
    actor = reads.context.actor
    return reads.run(lambda db: device_queries(db).one(actor, device_id), view=DeviceView)


@router.post("/{device_id}/approve", response_model=DeviceView, dependencies=MANAGES)
def approve_device(
    device_id: UUID, sent: DeviceStep, writes: SignedInWrites, registry: Registry
) -> Any:
    """Never by the person who paired it or uses it. A replacement retires the old record in the
    same step, and what the old phone still held is refused from then on."""
    return _change(device_id, writes, registry, lambda it: it.approve(device_id, sent.version))


@router.post("/{device_id}/suspend", response_model=DeviceView, dependencies=MANAGES)
def suspend_device(
    device_id: UUID, sent: SuspendDevice, writes: SignedInWrites, registry: Registry
) -> Any:
    """One person can do it. The person who uses it is told, and has to be heard within a day. A
    phone in the wrong hands also loses its codes. What it recorded and sends later is kept for
    support to look at."""
    reason = SuspensionReason(sent.reason)
    return _change(
        device_id,
        writes,
        registry,
        lambda it: it.suspend(device_id, sent.version, reason, sent.note),
    )


@router.post("/{device_id}/reactivate", response_model=DeviceView, dependencies=MANAGES)
def reactivate_device(
    device_id: UUID, sent: DeviceStep, writes: SignedInWrites, registry: Registry
) -> Any:
    """By one person, who is recorded, and never by whoever uses the phone. After `STOLEN` and
    `THEFT` it takes somebody else than who put it on hold (`second_person_needed`). Refused with
    `work_ended` when the person has no role there any more."""
    return _change(device_id, writes, registry, lambda it: it.reactivate(device_id, sent.version))


@router.post("/{device_id}/revoke", response_model=DeviceView, dependencies=MANAGES)
def revoke_device(
    device_id: UUID, sent: RevokeDevice, writes: SignedInWrites, registry: Registry
) -> Any:
    """Final. Events the device numbered after the revocation point go to review and move
    nothing."""
    reason = RevocationReason(sent.reason)
    return _change(
        device_id,
        writes,
        registry,
        lambda it: it.revoke(device_id, sent.version, reason, sent.after_sequence),
    )


def _change(
    device_id: UUID,
    writes: Writes,
    registry: DeviceRegistry,
    change: Callable[[DeviceCommands], None],
) -> Any:
    actor = writes.context.actor

    def changed(uow: UnitOfWork) -> Any:
        change(registry.commands(uow))
        return device_queries(uow.session).one(actor, device_id)

    return writes.run(
        changed,
        permit=lambda uow: registry.commands(uow).permit_managing(),
        view=DeviceView,
        latest=Latest(
            Subject("device", device_id), lambda db: device_queries(db).one(actor, device_id)
        ),
    )
