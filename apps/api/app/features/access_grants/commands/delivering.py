from dataclasses import replace
from uuid import UUID

from app.features.access_grants.commands.journal import GrantJournal
from app.features.access_grants.ports import AccessGrants, CodeMessage, CodeVault, HoldsOnParcels
from app.shared.request_context import RequestContext
from app.shared.secret import Secret


class Delivering:
    def __init__(
        self,
        context: RequestContext,
        grants: AccessGrants,
        vault: CodeVault,
        journal: GrantJournal,
        holds: HoldsOnParcels,
    ) -> None:
        self._context = context
        self._grants = grants
        self._vault = vault
        self._journal = journal
        self._holds = holds

    def message_for_bundle(self, bundle: UUID) -> CodeMessage | None:
        """None when none of them can be handed on any more. It says how many still can."""
        now = self._context.now()
        ids = self._grants.in_bundle(bundle)
        live = [
            stored
            for stored in self._grants.find_all(ids)
            if stored.grant.is_live and not stored.grant.has_expired(now)
        ]
        if not live or len(live) < len(ids):
            return None
        held = (one for one in live if self._holds.is_on_hold(one.grant.scope.parcel_id))
        message = self.message_for(next(held, live[0]).grant.id)
        return replace(message, parcels=len(live)) if message else None

    def message_for(self, grant_id: UUID) -> CodeMessage | None:
        """None when the code was used, replaced or timed out while the message waited, and while
        its parcel is on hold: then it is sent once the parcel goes on. Opening the code leaves an
        audit entry, which commits before anything is sent."""
        stored = self._grants.find(grant_id)
        sealed = self._grants.sealed_code(grant_id)
        if stored is None or sealed is None or stored.grant.has_expired(self._context.now()):
            return None
        grant = stored.grant
        if self._holds.is_on_hold(grant.scope.parcel_id):
            self._grants.take_back_announcement(grant_id)
            return None
        self._journal.note("access_grant.opened_to_send", grant, holder=stored.holder.kind.value)
        return CodeMessage(
            holder=stored.holder,
            purpose=grant.scope.purpose,
            parcel_id=grant.scope.parcel_id,
            expires_at=grant.validity.expires_at,
            code=Secret(self._vault.open(grant_id, sealed).code),
            is_another=grant.generation > 1,
        )
