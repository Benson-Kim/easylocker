from dataclasses import dataclass, replace
from uuid import UUID, uuid4

from app.features.access_grants.commands.journal import GrantJournal
from app.features.access_grants.commands.refusals import refusals
from app.features.access_grants.domain.errors import TooManyCodesError
from app.features.access_grants.domain.grant import (
    AccessGrant,
    GrantPurpose,
    GrantScope,
    GrantStatus,
    IssuedGrant,
    Validity,
)
from app.features.access_grants.domain.holder import CodeHolder
from app.features.access_grants.domain.needs import (
    FOLLOWS_THE_PARCEL,
    Need,
    ParcelFacts,
    needs_of,
)
from app.features.access_grants.domain.sealing import CodeSealer
from app.features.access_grants.ports import (
    AccessGrants,
    CodeGenerator,
    CodeVault,
    GrantRules,
    Parcels,
    RulesInForce,
    ServerKeys,
    Stored,
)
from app.shared.errors import Conflict, NotFound
from app.shared.request_context import RequestContext
from app.shared.scope import Scope


@dataclass(frozen=True)
class GrantAsked:
    """For a hand-off the parcel's state does not call for by itself: a transfer or a service."""

    scope: GrantScope
    holder: CodeHolder


class Issuing:
    """Makes and retires codes. Holds the parcel's lock, so one parcel's codes change one at a
    time, and takes the grants' locks after it."""

    def __init__(
        self,
        context: RequestContext,
        parcels: Parcels,
        grants: AccessGrants,
        rules: GrantRules,
        keys: ServerKeys,
        vault: CodeVault,
        codes: CodeGenerator,
        journal: GrantJournal,
    ) -> None:
        self._context = context
        self._parcels = parcels
        self._grants = grants
        self._rules = rules
        self._sealer = CodeSealer(keys.current, codes)
        self._vault = vault
        self._journal = journal

    def follow(self, parcel_id: UUID) -> None:
        """Gives the parcel the codes its state needs and revokes the others. It reads the state
        as it is now, so it may run late, twice or out of order."""
        parcel = self._parcels.lock(Scope.all_organisations(), parcel_id)
        if parcel is None:
            return
        needs = needs_of(parcel)
        for stored in self._grants.live_of_parcel(parcel.id):
            if not _still_wanted(stored.grant, parcel, needs):
                self._revoke(stored, "parcel_moved_on")
        for need in needs:
            self._meet(need)
            self._tell(need)

    def issue(self, asked: GrantAsked) -> UUID:
        """The same request again returns the grant that is already live."""
        with refusals():
            return self._issue_asked(asked)

    def _issue_asked(self, asked: GrantAsked) -> UUID:
        if asked.scope.purpose in FOLLOWS_THE_PARCEL:
            raise Conflict("This code is made when the parcel needs it.", code="not_on_request")
        parcel = self._parcels.lock(Scope.all_organisations(), asked.scope.parcel_id)
        if parcel is None:
            raise NotFound("Parcel not found.")
        if parcel.has_ended or not parcel.has_open_leg(asked.scope.leg_id):
            raise Conflict("The parcel has moved on.", code="grant_not_needed")
        latest = self._latest(asked.scope)
        need = Need(asked.scope, asked.holder)
        if latest is None or latest.grant.status is GrantStatus.CONSUMED:
            return self._issue(need, generation=1)
        if latest.grant.status is GrantStatus.LOCKED:
            raise Conflict(
                "Too many wrong codes were typed. Replace the code.", code="grant_locked"
            )
        if not latest.grant.is_live:
            if not self._may_follow(latest.grant):
                raise TooManyCodesError("the hand-off had its last code")
            return self._issue(need, generation=latest.grant.generation + 1)
        if latest.grant.scope != asked.scope or latest.holder != asked.holder:
            raise Conflict("Another party already has a code for this.", code="grant_exists")
        return latest.grant.id

    def hand_on(
        self, scope: GrantScope, holder: CodeHolder, codes: CodeGenerator, bundle: UUID
    ) -> None:
        """One of the parcels a rider gives to a colleague. All of them have the same code, which
        is sent once for the bundle. It works for hours and not for days, because whoever types
        it says that the colleague has the parcels."""
        for stored in self._grants.live_of_parcel(scope.parcel_id):
            if stored.grant.scope.purpose is GrantPurpose.TRANSFER:
                self._revoke(stored, "asked_again")
        latest, now = self._latest(scope), self._context.now()
        rules = self._rules_now()
        fresh = AccessGrant.issue(
            uuid4(),
            scope,
            Validity(now - rules.clock_skew, now + rules.hand_on_within),
            None,
            rules.limits,
            replace(self._sealer, codes=codes),
            now,
            latest.grant.generation + 1 if latest else 1,
        )
        stored = Stored(fresh.grant, holder, 1)
        self._journal.add(stored, self._vault.seal(fresh.grant.id, fresh.entry, None))
        self._grants.bundle(fresh.grant.id, bundle)

    def tell_bundle(self, bundle: UUID) -> None:
        self._journal.send_bundle(bundle)

    def replace(
        self, stored: Stored, parcel: ParcelFacts, *, because: str, person_checked: bool = False
    ) -> Stored:
        """A new code for the same hand-off. The old one stops working in this transaction."""
        need = _need_for(stored, parcel)
        if need is None:
            raise Conflict("The parcel no longer needs this code.", code="grant_not_needed")
        return self._replace(stored, need, because, person_checked=person_checked)

    def revoke(self, stored: Stored, *, because: str) -> None:
        self._revoke(stored, because)

    def _revoke(self, stored: Stored, because: str) -> None:
        events = stored.grant.revoke(self._context.now())
        self._journal.save(stored, "access_grant.revoked", events, reason=because)

    def _stop(self, stored: Stored, because: str) -> None:
        """No code may follow by itself, and this one must not open any more."""
        events = stored.grant.stop(self._context.now())
        self._journal.save(stored, "access_grant.stopped", events, reason=because)

    def _latest(self, scope: GrantScope) -> Stored | None:
        """Closed first when its time is over, so that it does not stand in the way of a new one."""
        latest = self._grants.latest(scope)
        if latest is not None and latest.grant.expire(self._context.now()):
            return self._journal.save(latest, "access_grant.expired")
        return latest

    def _meet(self, need: Need) -> None:
        """A locked code waits for a person: someone was guessing. So does one code too many."""
        latest = self._latest(need.scope)
        if latest is None:
            self._issue(need, generation=1)
            return
        grant = latest.grant
        if self._is_for_an_earlier_phone(latest, need):
            self._for_the_new_phone(latest, need)
        elif grant.is_live:
            if self._phone_changed(latest, need) and not self._replaced(
                latest, need, "phone_changed"
            ):
                self._stop(latest, "phone_changed")
        elif grant.status is GrantStatus.CONSUMED:
            if not grant.custody_event_due:
                self._issue(need, generation=1)
        elif grant.status is GrantStatus.EXPIRED and grant.replaced_by is None:
            self._replaced(latest, need, "expired")
        elif grant.status is not GrantStatus.LOCKED and self._may_follow(grant):
            self._issue(need, generation=grant.generation + 1)

    def _tell(self, need: Need) -> None:
        """Once for each code. A place can hold what it needs for days before the parcel comes."""
        if not need.tell_now:
            return
        latest = self._grants.latest(need.scope)
        if latest is not None and latest.grant.is_live:
            self._send_once(latest.grant.id)

    def _send_once(self, grant_id: UUID) -> None:
        if self._grants.announce(grant_id):
            self._journal.send_code(grant_id)

    def _is_for_an_earlier_phone(self, stored: Stored, need: Need) -> bool:
        if need.phone_since is None or stored.grant.status is GrantStatus.CONSUMED:
            return False
        return self._grants.made_at(stored.grant.id) < need.phone_since

    def _for_the_new_phone(self, latest: Stored, need: Need) -> None:
        """Two people looked at who asks, so what was typed wrong for the earlier phone does not
        count against this one."""
        grant = latest.grant
        if grant.is_live or (grant.can_be_replaced and grant.replaced_by is None):
            self._replace(latest, need, "phone_changed", person_checked=True)
        else:
            self._issue(need, generation=grant.generation + 1)

    def _phone_changed(self, stored: Stored, need: Need) -> bool:
        sealed = self._grants.sealed_code(stored.grant.id)
        if need.phone is None or sealed is None:
            return False
        return self._vault.phone_of(stored.grant.id, sealed) != need.phone

    def needs_a_check(self, grant: AccessGrant) -> bool:
        """Whether a person has to be checked before this code is replaced."""
        tried = self._grants.codes_tried(grant.scope)
        return not grant.may_be_followed(self._rules_now().limits, tried)

    def _may_follow(self, grant: AccessGrant) -> bool:
        if not self.needs_a_check(grant):
            return True
        self._journal.note("access_grant.limit_reached", grant)
        return False

    def _replaced(self, latest: Stored, need: Need, because: str) -> bool:
        if not self._may_follow(latest.grant):
            return False
        self._replace(latest, need, because)
        return True

    def _replace(
        self, stored: Stored, need: Need, because: str, *, person_checked: bool = False
    ) -> Stored:
        rules = self._rules_now()
        fresh = stored.grant.regenerate(
            uuid4(),
            self._validity(rules, need.scope),
            need.phone_suffix,
            rules.limits,
            self._sealer,
            self._context.now(),
            codes_tried=self._grants.codes_tried(stored.grant.scope),
            person_checked=person_checked,
        )
        self._journal.save(
            stored,
            "access_grant.replaced",
            reason=because,
            successor_id=str(fresh.grant.id),
            person_checked=person_checked,
        )
        return self._add(fresh, stored.holder, need)

    def _issue(self, need: Need, *, generation: int) -> UUID:
        need.holder.require_fit(need.scope)
        rules = self._rules_now()
        fresh = AccessGrant.issue(
            uuid4(),
            need.scope,
            self._validity(rules, need.scope),
            need.phone_suffix,
            rules.limits,
            self._sealer,
            self._context.now(),
            generation,
        )
        return self._add(fresh, need.holder, need).grant.id

    def _add(self, fresh: IssuedGrant, holder: CodeHolder, need: Need) -> Stored:
        stored = Stored(fresh.grant, holder, 1)
        self._journal.add(stored, self._vault.seal(fresh.grant.id, fresh.entry, need.phone))
        if need.tell_now:
            self._send_once(fresh.grant.id)
        return stored

    def _rules_now(self) -> RulesInForce:
        return self._rules.at(self._context.now())

    def _validity(self, rules: RulesInForce, scope: GrantScope) -> Validity:
        """Valid from a little before now, for a device whose clock is behind."""
        now = self._context.now()
        cap = rules.limits.cap_for(scope.delivery_mode)
        return Validity(now - rules.clock_skew, now + cap)


def _still_wanted(grant: AccessGrant, parcel: ParcelFacts, needs: tuple[Need, ...]) -> bool:
    if grant.scope.purpose in FOLLOWS_THE_PARCEL:
        return any(need.scope == grant.scope for need in needs)
    return not parcel.has_ended and parcel.has_open_leg(grant.scope.leg_id)


def _need_for(stored: Stored, parcel: ParcelFacts) -> Need | None:
    scope, needs = stored.grant.scope, needs_of(parcel)
    if not _still_wanted(stored.grant, parcel, needs):
        return None
    return next((need for need in needs if need.scope == scope), Need(scope, stored.holder))
