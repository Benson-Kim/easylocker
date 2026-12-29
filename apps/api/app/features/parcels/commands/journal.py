from collections.abc import Mapping
from types import MappingProxyType
from uuid import UUID

from app.features.parcels.domain.events import (
    ParcelCancelled,
    ParcelDisputed,
    ParcelEvent,
    ParcelRefusedBeforeDispatch,
    RecipientRefusedParcel,
)
from app.features.parcels.domain.parcel import Parcel
from app.features.parcels.events import (
    PARCEL_CANCELLED,
    PARCEL_CHANGED,
    PARCEL_DISPUTED,
    PARCEL_REFUSED,
    PARCEL_SEALED,
)
from app.features.parcels.ports import ParcelHistory
from app.shared.ports import AuditRecord, AuditTrail, Outbox, Subject, Topic

ANNOUNCED: Mapping[type[ParcelEvent], Topic] = MappingProxyType(
    {
        ParcelCancelled: PARCEL_CANCELLED,
        ParcelRefusedBeforeDispatch: PARCEL_CANCELLED,
        RecipientRefusedParcel: PARCEL_REFUSED,
        ParcelDisputed: PARCEL_DISPUTED,
    }
)
"""Which parcel events leave through the outbox under a name of their own, besides the one
`PARCEL_CHANGED` for each command. A topic needs a consumer, so each is added here
together with the first feature that listens."""


NOTHING_MORE: Mapping[str, str | None] = MappingProxyType({})


class ParcelJournal:
    """Writes down what a command did, in its transaction: history, audit and outbox. Every
    command that saves a parcel ends here, holding the parcel's lock."""

    def __init__(self, history: ParcelHistory, audit: AuditTrail, outbox: Outbox) -> None:
        self._history = history
        self._audit = audit
        self._outbox = outbox

    def record(
        self,
        action: str,
        parcel: Parcel,
        *,
        cause_id: UUID | None = None,
        facts: Mapping[str, str | None] = NOTHING_MORE,
    ) -> None:
        """facts are ids and reason codes from closed lists. They stay in the audit trail."""
        events = parcel.pull_events()
        subject = Subject("parcel", UUID(parcel.id))
        self._history.append(events, cause_id=cause_id)
        self._audit.record(
            AuditRecord(
                action,
                subject,
                {
                    "status": parcel.status,
                    "events": [type(event).__name__ for event in events],
                    **facts,
                },
                version=parcel.version,
            )
        )
        if events:
            self._outbox.enqueue(PARCEL_CHANGED, {"version": parcel.version}, subject=subject)
        if parcel.record.contents.sealed_goods and parcel.version == 1:
            self._outbox.enqueue(PARCEL_SEALED, {}, subject=subject)
        for event in events:
            topic = ANNOUNCED.get(type(event))
            if topic is not None:
                self._outbox.enqueue(
                    topic, {"version": event.header.parcel_version}, subject=subject
                )
