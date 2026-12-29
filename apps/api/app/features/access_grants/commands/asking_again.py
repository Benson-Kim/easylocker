from collections.abc import Callable
from uuid import UUID

from app.features.access_grants.commands.issuing import Issuing
from app.features.access_grants.commands.journal import GrantJournal
from app.features.access_grants.commands.refusals import require_no_hold
from app.features.access_grants.domain.grant import GrantPurpose, GrantStatus
from app.features.access_grants.domain.needs import needs_of
from app.features.access_grants.ports import AccessGrants, Parcels, Stored
from app.shared.errors import Conflict
from app.shared.request_context import RequestContext
from app.shared.scope import Scope


class AskingAgain:
    """The recipient did not get their code, or lost it. It goes to the phone on the parcel and to
    no other. The caller has let this recipient in."""

    def __init__(
        self,
        context: RequestContext,
        parcels: Parcels,
        grants: AccessGrants,
        issuing: Issuing,
        journal: GrantJournal,
    ) -> None:
        self._context = context
        self._parcels = parcels
        self._grants = grants
        self._issuing = issuing
        self._journal = journal

    def send_again(self, parcel_id: UUID, count: Callable[[], None]) -> None:
        """`count` may still refuse. It is called once it is certain that a message would go out.
        A locked code stays locked: a person has to look at who is asking."""
        parcel = self._parcels.lock(Scope.all_organisations(), parcel_id)
        needs = needs_of(parcel) if parcel else ()
        need = next((one for one in needs if one.scope.purpose is GrantPurpose.HANDOVER), None)
        if need is None:
            raise Conflict("Nobody needs a code for this parcel now.", code="no_code_needed")
        if parcel is not None:
            require_no_hold(parcel)
        if not need.tell_now:
            raise Conflict("The code goes out when the parcel is there.", code="not_there_yet")
        latest = self._grants.latest(need.scope)
        if latest is not None and latest.grant.status is GrantStatus.LOCKED:
            raise _locked()
        count()
        if latest is not None and self._works(latest):
            self._journal.note("access_grant.resent", latest.grant, reason="asked_by_recipient")
            self._journal.send_code(latest.grant.id)
            return
        self._issuing.follow(parcel_id)
        fresh = self._grants.latest(need.scope)
        if fresh is None or not self._works(fresh):
            raise _locked()

    def replace(self, parcel_id: UUID, reason: str) -> bool:
        """Another code instead of the one that was sent. The old one stops wherever there is
        network, and on a phone without any once it has some. False when none was sent, or when no
        more may be made without a person."""
        parcel = self._parcels.lock(Scope.all_organisations(), parcel_id)
        needs = needs_of(parcel) if parcel else ()
        need = next((one for one in needs if one.scope.purpose is GrantPurpose.HANDOVER), None)
        latest = self._grants.latest(need.scope) if need and need.tell_now else None
        if parcel is None or latest is None or not self._works(latest):
            return False
        if self._issuing.needs_a_check(latest.grant):
            return False
        self._issuing.replace(latest, parcel, because=reason)
        return True

    def _works(self, stored: Stored) -> bool:
        return stored.grant.is_live and not stored.grant.has_expired(self._context.now())


def _locked() -> Conflict:
    return Conflict("Somebody has to check who is asking first.", code="code_locked")
