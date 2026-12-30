from collections.abc import Collection, Sequence
from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from app.features.access_grants.commands.issuing import Issuing
from app.features.access_grants.commands.journal import GrantJournal
from app.features.access_grants.commands.refusals import refusals
from app.features.access_grants.domain.batch import ArmedRecord, GrantBatch, HandOff
from app.features.access_grants.domain.events import KnownRiskUse
from app.features.access_grants.domain.grant import AccessGrant, DeviceUse, DeviceUseAllowance
from app.features.access_grants.ports import (
    AccessGrants,
    BatchSigner,
    CodeVault,
    DeviceKeys,
    GrantBatches,
    GrantRules,
    Rejections,
    Stored,
    StoredBatch,
)
from app.shared.errors import Conflict, NotFound
from app.shared.ports import AuditRecord, AuditTrail, Subject
from app.shared.request_context import RequestContext
from easylocker_rules import Grant, make_verifier

MOST_IN_A_BATCH = 200
BATCHES_AT_ONCE = 20


@dataclass(frozen=True)
class ArmGrant:
    grant_id: UUID
    hand_off: HandOff


@dataclass(frozen=True)
class BatchMade:
    """`batch` is None when there is nothing to tell the device. `skipped` are grants that closed
    before they could be sent, or that the device already has."""

    batch: StoredBatch | None
    skipped: tuple[UUID, ...]


class DeviceBatches:
    """Tells a device which codes to accept and which to forget, in numbered signed messages."""

    def __init__(
        self,
        context: RequestContext,
        grants: AccessGrants,
        batches: GrantBatches,
        devices: DeviceKeys,
        vault: CodeVault,
        signer: BatchSigner,
        journal: GrantJournal,
        audit: AuditTrail,
    ) -> None:
        self._context = context
        self._grants = grants
        self._batches = batches
        self._devices = devices
        self._vault = vault
        self._signer = signer
        self._journal = journal
        self._audit = audit

    def make(
        self, device_id: UUID, arms: Sequence[ArmGrant] = (), forget: Collection[UUID] = ()
    ) -> BatchMade:
        """Includes every closed code the device has not been told of, also when nothing is armed.
        forget names codes that still open and that this device has no use for any more. What does
        not fit goes into the next one."""
        wanted = {arm.grant_id: arm.hand_off for arm in arms}
        if len(wanted) + len(forget) > MOST_IN_A_BATCH:
            raise Conflict("Send fewer codes at once.", code="batch_too_large")
        secret = self._devices.lock_active(device_id)
        if secret is None:
            raise Conflict("The device is not active.", code="device_not_active")
        found = self._grants.find_all(wanted)
        if len(found) != len(wanted):
            raise NotFound("There is no such code.")
        armed, held = [], self._grants.held_by(device_id)
        for stored in found:
            if stored.grant.id in held:
                continue
            record = self._arm(stored, device_id, wanted[stored.grant.id], secret)
            if record is not None:
                armed.append(record)
        room = MOST_IN_A_BATCH - len(armed) - len(forget)
        revoked = (*forget, *self._grants.closed_on(device_id, room))
        sent = {record.grant.id for record in armed}
        skipped = tuple(grant_id for grant_id in wanted if grant_id not in sent)
        if not armed and not revoked:
            return BatchMade(None, skipped)
        sequence = self._batches.last_sequence(device_id) + 1
        return BatchMade(
            self._send(GrantBatch(device_id, sequence, tuple(armed), revoked)), skipped
        )

    def waiting(self, device_id: UUID, held_through: int) -> Sequence[StoredBatch]:
        """What the device does not have, exactly as it was sent the first time."""
        return self._batches.after(device_id, held_through, BATCHES_AT_ONCE)

    def acknowledge(self, device_id: UUID, through: int) -> int:
        """The device has applied every batch up to this number. Returns how many grants it
        armed. A repeat changes nothing."""
        if through < 0 or through > self._batches.last_sequence(device_id):
            raise Conflict("No such batch was sent to this device.", code="unknown_batch")
        now, armed = self._context.now(), 0
        for stored in self._grants.find_all(self._batches.acknowledge(device_id, through, now)):
            if stored.grant.acknowledge(device_id, now):
                self._journal.save(stored, "access_grant.armed", device_id=str(device_id))
                armed += 1
        return armed

    def _arm(
        self, stored: Stored, device_id: UUID, hand_off: HandOff, secret: bytes
    ) -> ArmedRecord | None:
        grant, now = stored.grant, self._context.now()
        sealed = self._grants.sealed_code(grant.id)
        if sealed is None or grant.has_expired(now):
            return None
        with refusals():
            hand_off.require_fit(grant)
            grant.push(device_id, now)
        entry = self._vault.open(grant.id, sealed)
        self._journal.save(stored, "access_grant.sent_to_device", device_id=str(device_id))
        return ArmedRecord(grant, hand_off, make_verifier(secret, grant.sealed.terms, entry))

    def _send(self, batch: GrantBatch) -> StoredBatch:
        signer = self._signer
        signature = signer.sign(batch.signed_bytes(signer.alg, signer.key_id))
        stored = StoredBatch(batch, signature, signer.alg, signer.key_id)
        self._batches.add(stored, self._context.now())
        self._audit.record(
            AuditRecord(
                "grant_batch.sent",
                Subject("device", batch.device_id),
                {
                    "sequence": batch.sequence,
                    "armed": len(batch.arm),
                    "revoked": len(batch.revoke),
                },
            )
        )
        return stored


class GrantsForCustody:
    """Answers `DeviceGrants`."""

    def __init__(
        self,
        context: RequestContext,
        grants: AccessGrants,
        rejections: Rejections,
        rules: GrantRules,
        journal: GrantJournal,
        issuing: Issuing,
    ) -> None:
        self._context = context
        self._grants = grants
        self._rejections = rejections
        self._rules = rules
        self._journal = journal
        self._issuing = issuing

    def for_event(self, grant_id: UUID, device_id: UUID, handover_id: UUID) -> Grant | None:
        stored = self._grants.find(grant_id)
        if stored is None:
            return None
        cap = self._rules.at(self._context.now()).limits.offline_cap
        return stored.grant.as_custody_grant(device_id, handover_id, cap)

    def consume(
        self, grant_id: UUID, device_id: UUID, handover_id: UUID, effective_at: datetime
    ) -> None:
        """The rule judged when the event arrived and which riders took part, so neither is asked
        again: a waiting event may be applied long after it came in."""
        stored = self._grants.find(grant_id)
        if stored is None:
            raise NotFound("There is no such code.")
        grant = stored.grant
        was_due = grant.custody_event_due
        rules = self._rules.at(self._context.now())
        rider = grant.scope.bound_rider_id
        events = grant.record_device_use(
            DeviceUse(
                device_id=device_id,
                handover_id=handover_id,
                effective_at=effective_at,
                received_at=effective_at,
                rider_ids=frozenset({rider}) if rider else frozenset(),
            ),
            DeviceUseAllowance(rules.limits.offline_cap, rules.clock_skew),
        )
        if not events and not was_due:
            return
        action = "access_grant.consumed" if events else "access_grant.custody_recorded"
        self._journal.save(stored, action, device_id=str(device_id), handover_id=str(handover_id))
        if any(isinstance(event, KnownRiskUse) for event in events):
            self._journal.note("access_grant.used_after_closing", grant, device_id=str(device_id))
            self._retire_successors(grant)

    def revoke_all_on(self, device_id: UUID) -> int:
        live = self._grants.live_on(device_id)
        for stored in live:
            self._issuing.revoke(stored, because="device_lost")
        for parcel_id in sorted({stored.grant.scope.parcel_id for stored in live}):
            self._journal.ask_for_grants(parcel_id)
        return len(live)

    def reject(
        self, grant_id: UUID, device_id: UUID, sequence: int, location_id: UUID | None = None
    ) -> bool:
        stored = self._grants.find(grant_id)
        if stored is None or device_id not in stored.grant.acknowledged_by_device:
            return False
        grant, now = stored.grant, self._context.now()
        before = grant.attempts
        events = grant.record_device_rejection(device_id, sequence, now)
        if grant.attempts == before:
            return False
        self._rejections.add(grant, location_id=location_id, source_id=device_id, at=now)
        self._journal.save(
            stored, "access_grant.refused", events, device_id=str(device_id), sequence=sequence
        )
        return True

    def _retire_successors(self, grant: AccessGrant) -> None:
        """The parcel is gone, so a newer code must not open anything any more."""
        following = grant.replaced_by
        while following is not None:
            successor = self._grants.find(following)
            if successor is None:
                return
            if successor.grant.is_live:
                self._issuing.revoke(successor, because="earlier_code_used")
            following = successor.grant.replaced_by
