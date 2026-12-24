from uuid import UUID

from app.features.access_grants.commands.journal import GrantJournal
from app.features.access_grants.ports import AccessGrants
from app.shared.request_context import RequestContext


class Expiring:
    def __init__(
        self, context: RequestContext, grants: AccessGrants, journal: GrantJournal
    ) -> None:
        self._context = context
        self._grants = grants
        self._journal = journal

    def expire(self, grant_id: UUID) -> bool:
        """Clears the code, and asks whether the parcel still needs one."""
        stored = self._grants.find(grant_id)
        if stored is None or not stored.grant.expire(self._context.now()):
            return False
        self._journal.save(stored, "access_grant.expired")
        self._journal.ask_for_grants(stored.grant.scope.parcel_id)
        return True
