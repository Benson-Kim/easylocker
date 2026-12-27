from uuid import UUID

from app.features.access_grants.commands.journal import GrantJournal
from app.features.access_grants.ports import AccessGrants, CodeMessage, CodeVault
from app.shared.request_context import RequestContext
from app.shared.secret import Secret


class Delivering:
    def __init__(
        self,
        context: RequestContext,
        grants: AccessGrants,
        vault: CodeVault,
        journal: GrantJournal,
    ) -> None:
        self._context = context
        self._grants = grants
        self._vault = vault
        self._journal = journal

    def message_for(self, grant_id: UUID) -> CodeMessage | None:
        """None when the code was used, replaced or timed out while the message waited. Opening
        the code leaves an audit entry, which commits before anything is sent."""
        stored = self._grants.find(grant_id)
        sealed = self._grants.sealed_code(grant_id)
        if stored is None or sealed is None or stored.grant.has_expired(self._context.now()):
            return None
        grant = stored.grant
        self._journal.note("access_grant.opened_to_send", grant, holder=stored.holder.kind.value)
        return CodeMessage(
            holder=stored.holder,
            purpose=grant.scope.purpose,
            parcel_id=grant.scope.parcel_id,
            expires_at=grant.validity.expires_at,
            code=Secret(self._vault.open(grant_id, sealed).code),
            is_another=grant.generation > 1,
        )
