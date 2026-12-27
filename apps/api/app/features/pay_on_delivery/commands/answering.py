from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID

from app.features.pay_on_delivery.commands.journal import note
from app.features.pay_on_delivery.domain.record import (
    CodRecord,
    CodStatus,
    ConfirmedBy,
    WaiveReason,
)
from app.features.pay_on_delivery.events import SELLER_ANSWERED, SELLER_SAID_REPAID
from app.features.pay_on_delivery.policy import PayOnDeliveryPolicy
from app.features.pay_on_delivery.ports import (
    ClaimRulesInForce,
    CodRecords,
    PaidParcel,
    PaidParcels,
)
from app.shared.errors import Forbidden, NotFound
from app.shared.ports import AuditTrail, Outbox, Subject, Topic
from app.shared.request_context import ActorKind, RequestContext


@dataclass(frozen=True)
class Answer:
    parcel_id: UUID
    version: int


@dataclass(frozen=True)
class Waiver(Answer):
    reason: WaiveReason
    note: str = field(default="", repr=False)


class Answering:
    """The seller says what became of the money, in their own signed-in session. An answer starts
    the recipient's time to collect again, and lets the hand-over go ahead if it releases."""

    def __init__(
        self,
        context: RequestContext,
        policy: PayOnDeliveryPolicy,
        parcels: PaidParcels,
        records: CodRecords,
        rules: ClaimRulesInForce,
        audit: AuditTrail,
        outbox: Outbox,
    ) -> None:
        self._context = context
        self._policy = policy
        self._parcels = parcels
        self._records = records
        self._rules = rules
        self._audit = audit
        self._outbox = outbox

    def permit(self, parcel_id: UUID) -> None:
        if not self._records.is_owned(self._policy.answer(self._context.actor), parcel_id):
            raise NotFound("No payment is expected for this parcel.")

    def confirm(self, answer: Answer) -> None:
        self._decide(
            answer,
            "confirmed",
            lambda record, by, now: record.confirm(ConfirmedBy.SELLER_SESSION, by, now),
        )

    def dispute(self, answer: Answer) -> None:
        self._decide(answer, "disputed", lambda record, by, now: record.dispute(by, now))

    def waive(self, waiver: Waiver) -> None:
        self._decide(
            waiver,
            "waived",
            lambda record, by, now: record.waive(waiver.reason, waiver.note, by, now),
        )

    def say_repaid(self, answer: Answer) -> None:
        """It stays in the list of support, who asks the recipient."""
        person, now = self._person(), self._context.now()
        parcel, record = self._locked(answer)
        if parcel.ended_without_delivery:
            record.open_settlement(now)
        record.say_repaid(person, now)
        self._records.save(record, answer.version)
        note(self._audit, "said_repaid", record)
        self._announce(SELLER_SAID_REPAID, record)

    def _decide(
        self, answer: Answer, action: str, decide: Callable[[CodRecord, UUID, datetime], None]
    ) -> None:
        person, now = self._person(), self._context.now()
        parcel, record = self._locked(answer)
        decide(record, person, now)
        self._records.save(record, answer.version)
        parcel.resume_deadline()
        if record.status in (CodStatus.CONFIRMED, CodStatus.WAIVED):
            parcel.leave_time_to_collect(self._rules.rules_at(now).collect_after_answer)
        note(self._audit, action, record)
        self._announce(SELLER_ANSWERED, record)

    def _locked(self, answer: Answer) -> tuple[PaidParcel, CodRecord]:
        self.permit(answer.parcel_id)
        parcel = self._parcels.lock(answer.parcel_id)
        scope = self._policy.answer(self._context.actor)
        record = self._records.lock(scope, answer.parcel_id)
        if parcel is None or record is None:
            raise NotFound("No payment is expected for this parcel.")
        record.require_version(answer.version)
        return parcel, record

    def _announce(self, topic: Topic, record: CodRecord) -> None:
        subject = Subject("parcel", record.parcel_id)
        self._outbox.enqueue(topic, {"version": record.version}, subject=subject)

    def _person(self) -> UUID:
        """No device and no job answers for a seller."""
        actor = self._context.actor
        if actor.kind is not ActorKind.PERSON or actor.id is None:
            raise Forbidden("Only a person of the seller can answer.")
        return actor.id
