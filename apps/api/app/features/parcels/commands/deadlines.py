from app.features.parcels.commands.journal import ParcelJournal
from app.features.parcels.domain.parcel import Parcel
from app.features.parcels.ports import ParcelRepository
from app.shared.request_context import RequestContext
from easylocker_rules.custody import TERMINAL_STATES


class HeldParcel:
    """A parcel under its lock, for a feature that makes the recipient wait. The caller has
    authorised itself. Each change saves and records itself."""

    def __init__(
        self,
        context: RequestContext,
        parcels: ParcelRepository,
        journal: ParcelJournal,
        parcel: Parcel,
    ) -> None:
        self._context = context
        self._parcels = parcels
        self._journal = journal
        self._parcel = parcel

    @property
    def has_ended(self) -> bool:
        return self._parcel.status in TERMINAL_STATES

    def pause_deadline(self) -> bool:
        """False when nobody has to collect the parcel by a certain time, or that time stands
        still already."""
        if not self._parcel.may_pause_deadline:
            return False
        self._parcel.pause_deadline(self._context.now())
        self._save("parcel.deadline_paused")
        return True

    def resume_deadline(self) -> None:
        """Harmless when it is not paused."""
        if self._parcel.deadline_is_paused:
            self._parcel.resume_deadline(self._context.now())
            self._save("parcel.deadline_resumed")

    def _save(self, action: str) -> None:
        self._parcels.save(self._parcel)
        self._journal.record(action, self._parcel)
