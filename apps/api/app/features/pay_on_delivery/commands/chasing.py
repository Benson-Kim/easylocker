from collections.abc import Mapping
from types import MappingProxyType
from uuid import UUID

from app.features.pay_on_delivery.commands.journal import note
from app.features.pay_on_delivery.domain.record import AnswerTimes, Step
from app.features.pay_on_delivery.events import (
    RECIPIENT_MUST_CHOOSE,
    SELLER_REMINDER_DUE,
    SETTLEMENT_OPENED,
    WAIT_ENDED,
)
from app.features.pay_on_delivery.ports import CodRecords, PaidParcels
from app.shared.ports import AuditTrail, Outbox, Subject, Topic
from app.shared.request_context import RequestContext
from app.shared.scope import Scope

TOLD: Mapping[Step, Topic] = MappingProxyType(
    {
        Step.REMIND_SELLER: SELLER_REMINDER_DUE,
        Step.TELL_RECIPIENT: RECIPIENT_MUST_CHOOSE,
        Step.END_WAIT: WAIT_ENDED,
        Step.OPEN_SETTLEMENT: SETTLEMENT_OPENED,
    }
)
"""Support is not told. It finds the rest in its own list."""


class Chasing:
    """What happens by itself while a recipient's claim has no answer, and after a parcel that was
    paid ended without a delivery. None of it releases the parcel or closes the matter."""

    def __init__(
        self,
        context: RequestContext,
        parcels: PaidParcels,
        records: CodRecords,
        audit: AuditTrail,
        outbox: Outbox,
    ) -> None:
        self._context = context
        self._parcels = parcels
        self._records = records
        self._audit = audit
        self._outbox = outbox

    def chase(self, parcel_id: UUID, times: AnswerTimes) -> int:
        """How many steps it took. Two workers may run it at once: the second finds none due."""
        parcel = self._parcels.lock(parcel_id)
        record = self._records.lock(Scope.all_organisations(), parcel_id)
        if parcel is None or record is None:
            return 0
        now = self._context.now()
        if parcel.ended_without_delivery:
            steps = record.chase_settlement(times, now)
        else:
            steps = [] if parcel.has_ended else record.chase(times, now)
        if not steps:
            return 0
        self._records.save_steps(record)
        paused = False
        if Step.END_WAIT in steps:
            parcel.resume_deadline()
        elif Step.TELL_RECIPIENT in steps:
            paused = parcel.pause_deadline()
        note(
            self._audit,
            "chased",
            record,
            steps=[step.value for step in steps],
            deadline_paused=paused,
        )
        for step in steps:
            if step in TOLD:
                self._outbox.enqueue(
                    TOLD[step], {"version": record.version}, subject=Subject("parcel", parcel_id)
                )
        return len(steps)
