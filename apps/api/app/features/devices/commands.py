from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from app.features.devices.domain import (
    CHOSEN_REASONS,
    IN_WRONG_HANDS,
    Device,
    DeviceKey,
    DeviceKind,
    DeviceStatus,
    Owner,
    Purpose,
    Replacement,
    RevocationReason,
    Suspension,
    SuspensionReason,
    request_message,
)
from app.features.devices.events import (
    DEVICE_KEY_LOST,
    DEVICE_REACTIVATED,
    DEVICE_REVOKED,
    DEVICE_SUSPENDED,
)
from app.features.devices.policy import DevicePolicy
from app.features.devices.ports import Devices, People, Sites, VerifierKeys
from app.shared.errors import (
    Conflict,
    NotFound,
    StaleVersion,
    Unauthenticated,
    ValidationFailed,
)
from app.shared.ports import AuditRecord, AuditTrail, Outbox, Subject
from app.shared.request_context import RequestContext
from app.shared.scope import Scope
from app.shared.secret import Secret

WORK_ENDED = "Their work here ended."

__all__ = [
    "Device",
    "DeviceCommands",
    "DeviceKind",
    "DeviceLogs",
    "DeviceStatus",
    "PairDevice",
    "Paired",
    "Purpose",
    "SuspensionReason",
    "request_message",
]


@dataclass(frozen=True)
class OldDevice:
    """What the phone still knows about the record it lost."""

    device_id: UUID
    key_id: str
    alg: str
    last_sequence: int | None


@dataclass(frozen=True)
class PairDevice:
    kind: DeviceKind
    key: DeviceKey
    location_id: UUID | None = None
    replaces: OldDevice | None = None
    app_version: str | None = None
    model: str | None = None


@dataclass(frozen=True)
class SignedRequest:
    """The request as it arrived, with the signature made by the key it wants to register."""

    body: bytes
    signature: str


@dataclass(frozen=True)
class Paired:
    device_id: UUID
    verifier: Secret


class DeviceJournal:
    """Keeps a changed device and writes down what was done to it."""

    def __init__(self, devices: Devices, audit: AuditTrail, outbox: Outbox) -> None:
        self._devices = devices
        self._audit = audit
        self._outbox = outbox

    def saved(self, action: str, device: Device, before: int) -> None:
        self._devices.save(device, before)
        self.record(action, device)
        held = device.suspension
        if action == "device.suspended" and held is not None:
            person = device.owner.user_id or device.registered_by
            self._outbox.enqueue(
                DEVICE_SUSPENDED,
                {
                    "reason": held.reason.value,
                    "person_id": str(person),
                    "organisation_id": str(device.owner.organisation_id),
                    "in_wrong_hands": held.reason in IN_WRONG_HANDS,
                },
                subject=Subject("device", device.id),
            )

    def record(self, action: str, device: Device) -> None:
        subject = Subject("device", device.id)
        self._audit.record(AuditRecord(action, subject, device.snapshot(), version=device.version))


class DeviceCommands:
    def __init__(
        self,
        context: RequestContext,
        devices: Devices,
        verifiers: VerifierKeys,
        sites: Sites,
        people: People,
        audit: AuditTrail,
        outbox: Outbox,
        policy: DevicePolicy,
    ) -> None:
        self._context = context
        self._devices = devices
        self._verifiers = verifiers
        self._sites = sites
        self._people = people
        self._journal = DeviceJournal(devices, audit, outbox)
        self._outbox = outbox
        self._policy = policy

    def permit_pairing(self) -> None:
        self._policy.pair(self._context.actor)

    def permit_managing(self) -> None:
        self._policy.manage(self._context.actor)

    def pair(self, command: PairDevice, request: SignedRequest) -> Paired:
        """Registers a key once. The answer can be lost, so the same person asking again with the
        same key gets the same device."""
        scope = self._policy.pair_kind(self._context.actor, command.kind)
        key = command.key.public
        if not key.verifies(request_message(Purpose.PAIR, request.body), request.signature):
            raise Unauthenticated("The request is not signed with the key it registers.")
        owner = self._owner_for(command, scope)
        self._devices.lock_owner(owner)
        known = self._devices.find_by_key(key)
        if known is not None:
            return self._again(known, owner)
        return self._first_time(command, owner)

    def registration_of(self, device_id: UUID) -> Paired:
        """For the person who paired it, whose repeated request is being answered."""
        sealed = self._devices.sealed_verifier(device_id)
        return Paired(device_id, self._verifiers.open(device_id, sealed))

    def approve(self, device_id: UUID, version: int) -> None:
        """Activates a further device, and retires the one it replaces in the same step."""
        now, approver = self._context.now(), self._person()
        scope = self._policy.manage(self._context.actor)
        wanted = self._devices.lock(scope, [device_id]).get(device_id)
        if wanted is None:
            raise NotFound("Device not found.")
        self._require_version(wanted, version)
        if wanted.replaces is not None:
            self._retire(wanted, approver, now)
        wanted.approve(approver, now)
        self._journal.saved("device.approved", wanted, version)

    def suspend(self, device_id: UUID, version: int, reason: SuspensionReason, note: str) -> None:
        if reason is SuspensionReason.LEFT:
            raise ValidationFailed("Choose why the phone is put on hold.")
        by = self._person()
        self._change(
            "device.suspended",
            device_id,
            version,
            lambda it, now: it.suspend(Suspension(now, reason, note, by), now),
        )

    def reactivate(self, device_id: UUID, version: int) -> None:
        person = self._person()

        def lift(device: Device, now: datetime) -> None:
            owner = device.owner
            if owner.user_id and not self._people.work_with_a_phone(
                owner.user_id, owner.organisation_id
            ):
                raise Conflict("This person does not work there any more.", code="work_ended")
            device.reactivate(person, now)

        self._change("device.reactivated", device_id, version, lift)
        self._outbox.enqueue(DEVICE_REACTIVATED, {}, subject=Subject("device", device_id))

    def revoke(
        self,
        device_id: UUID,
        version: int,
        reason: RevocationReason,
        after_sequence: int | None = None,
    ) -> None:
        if reason not in CHOSEN_REASONS:
            raise ValidationFailed("Choose why the device is revoked.")
        person = self._person()
        self._change(
            "device.revoked",
            device_id,
            version,
            lambda device, now: device.revoke(reason, person, now, after_sequence),
        )
        self._outbox.enqueue(DEVICE_REVOKED, {}, subject=Subject("device", device_id))

    def _owner_for(self, command: PairDevice, scope: Scope) -> Owner:
        actor = self._context.actor
        if command.location_id is not None:
            organisation = self._sites.organisation_of(actor, command.location_id)
            if not scope.covers(organisation):
                raise NotFound("Location not found.")
            return Owner(organisation, location_id=command.location_id)
        if command.kind is not DeviceKind.FIELD_PHONE:
            raise ValidationFailed("This kind of device belongs to a location.")
        if actor.organisation_id is None:
            raise ValidationFailed("Choose an organisation first.")
        return Owner(actor.organisation_id, user_id=self._person())

    def _again(self, known: Device, owner: Owner) -> Paired:
        if known.owner != owner or known.registered_by != self._person():
            raise Conflict("This key belongs to another device.", code="key_taken")
        if known.status is DeviceStatus.REVOKED:
            raise Conflict("This key was retired. Make a new one.", code="key_retired")
        return self.registration_of(known.id)

    def _first_time(self, command: PairDevice, owner: Owner) -> Paired:
        now = self._context.now()
        replaces = self._old_device(command.replaces, owner) if command.replaces else None
        device = Device.register(
            command.kind,
            owner,
            command.key,
            self._person(),
            now,
            app_version=command.app_version,
            model=command.model,
            replaces=replaces,
        )
        if replaces is None and not self._devices.owner_has_any(owner):
            device.activate_as_first(now)
        verifier = self._verifiers.new()
        self._devices.add(device, self._verifiers.seal(device.id, verifier))
        self._journal.record("device.registered", device)
        return Paired(device.id, verifier)

    def _old_device(self, named: OldDevice, owner: Owner) -> Replacement:
        scope = Scope.organisation(owner.organisation_id)
        old = self._devices.lock(scope, [named.device_id]).get(named.device_id)
        if old is None or (old.key.public.alg, old.key.public.key_id) != (named.alg, named.key_id):
            raise NotFound("The old device was not found.", code="old_device_not_found")
        old.require_replaceable_by(owner)
        return Replacement(old.id, named.last_sequence)

    def _retire(self, successor: Device, approver: UUID, now: datetime) -> None:
        claim = successor.replaces
        if claim is None:
            return
        scope = Scope.organisation(successor.owner.organisation_id)
        old = self._devices.lock(scope, [claim.device_id])[claim.device_id]
        before = old.version
        lost = old.retire_for(successor, approver, now)
        self._journal.saved("device.retired", old, before)
        self._outbox.enqueue(
            DEVICE_KEY_LOST,
            {
                "events_lost": lost is not None,
                "first_lost": lost.first_sequence if lost else None,
                "last_lost": lost.last_sequence if lost else None,
            },
            subject=Subject("device", old.id),
        )

    def _change(
        self, action: str, device_id: UUID, version: int, change: Callable[[Device, datetime], None]
    ) -> None:
        scope = self._policy.manage(self._context.actor)
        device = self._devices.lock(scope, [device_id]).get(device_id)
        if device is None:
            raise NotFound("Device not found.")
        self._require_version(device, version)
        change(device, self._context.now())
        self._journal.saved(action, device, version)

    @staticmethod
    def _require_version(device: Device, version: int) -> None:
        if device.version != version:
            raise StaleVersion

    def _person(self) -> UUID:
        actor = self._context.actor
        if actor.id is None:
            raise Unauthenticated
        return actor.id


class EndingWork:
    """For the server, when a person lost a role."""

    def __init__(
        self,
        context: RequestContext,
        devices: Devices,
        people: People,
        audit: AuditTrail,
        outbox: Outbox,
    ) -> None:
        self._context = context
        self._devices = devices
        self._people = people
        self._journal = DeviceJournal(devices, audit, outbox)

    def work_ended(self, user_id: UUID, organisation_id: UUID) -> int:
        """Their phones stop when no other role of
        theirs there needs one. A phone nobody approved yet is turned down."""
        if self._people.work_with_a_phone(user_id, organisation_id):
            return 0
        now, held = self._context.now(), 0
        ids = self._devices.active_of(user_id, organisation_id)
        for device in self._devices.lock(Scope.organisation(organisation_id), ids).values():
            before = device.version
            if device.status is DeviceStatus.REGISTERED:
                device.turn_down(now)
                self._journal.saved("device.revoked", device, before)
            elif device.status is DeviceStatus.ACTIVE:
                reason = SuspensionReason.LEFT
                device.suspend(Suspension(now, reason, WORK_ENDED, None), now)
                self._journal.saved("device.suspended", device, before)
            else:
                continue
            held += 1
        return held


class DeviceLogs:
    """What the custody feature does to a device while it takes in and judges its log. Holding
    the device's row keeps two batches of one device, and a revocation, apart."""

    def __init__(self, devices: Devices) -> None:
        self._devices = devices

    def lock(self, device_id: UUID) -> Device:
        found = self._devices.lock(Scope.all_organisations(), [device_id]).get(device_id)
        if found is None:
            raise NotFound("Device not found.")
        return found

    def save(self, device: Device) -> None:
        self._devices.save_log(device)
