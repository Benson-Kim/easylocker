from collections.abc import Collection
from uuid import UUID

from app.features.messages.domain.kinds import CAN_BE_STOPPED, Kind, Language
from app.features.messages.ports import Preference, Preferences, Recipients
from app.shared.errors import NotFound
from app.shared.ports import AuditRecord, AuditTrail, Subject
from app.shared.request_context import RequestContext


class Choosing:
    def __init__(
        self,
        context: RequestContext,
        recipients: Recipients,
        preferences: Preferences,
        audit: AuditTrail,
    ) -> None:
        self._context = context
        self._recipients = recipients
        self._preferences = preferences
        self._audit = audit

    def choose(self, parcel_id: UUID, language: Language, stopped: Collection[Kind]) -> Preference:
        """For every later message to the number of this parcel. What a person needs to get the
        parcel cannot be stopped. The caller has checked that the parcel is theirs."""
        phone = self._recipients.phone_of(parcel_id)
        if phone is None:
            raise NotFound("Parcel not found.")
        chosen = Preference(language, frozenset(stopped) & CAN_BE_STOPPED)
        self._preferences.save(phone, chosen, self._context.now())
        self._audit.record(
            AuditRecord(
                "message_preference.chosen",
                Subject("parcel", parcel_id),
                {
                    "language": language.value,
                    "stopped": sorted(kind.value for kind in chosen.stopped),
                },
            )
        )
        return chosen
