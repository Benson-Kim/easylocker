from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from hmac import compare_digest
from uuid import UUID, uuid4

from app.features.buyers.commands.refusals import link_not_found, nothing_open
from app.features.buyers.commands.throttle import Tries, WayInThrottle
from app.features.buyers.domain.visit import (
    KNOWN_AFTER_THE_END,
    LINK_FOR,
    OWNER_FOR,
    ParcelLink,
    Standing,
    Visit,
)
from app.features.buyers.policy import BuyerPolicy
from app.features.buyers.ports import AuditTrail, KnownParcel, Links, Parcels, Tokens, Visits
from app.shared.errors import NotFound
from app.shared.outcomes import Refused
from app.shared.ports import AuditRecord, Subject
from app.shared.request_context import RequestContext
from app.shared.secret import Secret
from easylocker_rules import phone_suffix
from easylocker_rules.custody import TERMINAL_STATES

NO_DIGITS = "----"


@dataclass(frozen=True)
class Entered:
    """visit_token is empty when the browser keeps the one it has."""

    standing: Standing
    visit_token: Secret | None = None


@dataclass(frozen=True)
class NotMatched:
    tries_left: int


@dataclass(frozen=True)
class MadeLink:
    link_token: Secret = field(repr=False)
    expires_at: datetime


@dataclass(frozen=True)
class OpenVisit:
    visit: Visit
    parcel: KnownParcel


class Doorkeeper:
    """Finds the visit a token belongs to. One that ended, whose parcel is long over, or that was
    opened for a phone the parcel no longer goes to, is no visit."""

    def __init__(
        self, context: RequestContext, parcels: Parcels, visits: Visits, tokens: Tokens
    ) -> None:
        self._context = context
        self._parcels = parcels
        self._visits = visits
        self._tokens = tokens

    def find(self, token: Secret | None) -> OpenVisit | None:
        if token is None:
            return None
        visit = self._visits.with_token(self._tokens.hash(token))
        if visit is None or not visit.is_live(self._context.now()):
            return None
        parcel = self.known(self._parcels.with_id(visit.parcel_id))
        if parcel is None or not self.is_for(token, visit.phone_mark, parcel):
            return None
        return OpenVisit(visit, parcel)

    def known(self, parcel: KnownParcel | None) -> KnownParcel | None:
        if parcel is None or parcel.status not in TERMINAL_STATES:
            return parcel
        is_recent = self._context.now() < parcel.changed_at + KNOWN_AFTER_THE_END
        return parcel if is_recent else None

    def is_for(self, token: Secret, phone_mark: bytes, parcel: KnownParcel) -> bool:
        return compare_digest(phone_mark, self._tokens.mark(token, parcel.phone))


class Entering:
    """The way to one parcel for somebody without an account. An unknown number and wrong digits
    are one answer, after the same work."""

    def __init__(
        self,
        context: RequestContext,
        parcels: Parcels,
        visits: Visits,
        links: Links,
        tokens: Tokens,
        doorkeeper: Doorkeeper,
        audit: AuditTrail,
        policy: BuyerPolicy,
        tell_staff: Callable[[], None],
    ) -> None:
        self._context = context
        self._parcels = parcels
        self._visits = visits
        self._links = links
        self._tokens = tokens
        self._doorkeeper = doorkeeper
        self._audit = audit
        self._policy = policy
        self._tell_staff = tell_staff

    def with_number(
        self, number: Secret, digits: Secret, throttle: WayInThrottle, current: Secret | None
    ) -> Entered | NotMatched | Refused:
        tries = throttle.on(number)
        tries.spend()
        parcel = self._doorkeeper.known(self._parcels.with_number(number))
        if not _match(parcel, digits) or parcel is None:
            return self._not_matched(tries, throttle)
        tries.was_right()
        self.leave(current)
        return self._enter(parcel, uuid4(), Standing.OWNER)

    def with_digits(
        self, token: Secret | None, digits: Secret, throttle: WayInThrottle
    ) -> Entered | NotMatched | Refused:
        found = self._doorkeeper.find(token)
        if found is None:
            raise nothing_open()
        visit, parcel = found.visit, found.parcel
        is_first = visit.standing is Standing.READER
        tries = (throttle.by_first_opener if is_first else throttle.on)(parcel.number)
        tries.spend()
        if not _match(parcel, digits):
            return self._not_matched(tries, throttle)
        tries.was_right()
        visit.prove(self._context.now())
        self._visits.save(visit)
        return Entered(visit.standing)

    def with_link(self, link_token: Secret, current: Secret | None) -> Entered:
        now = self._context.now()
        link = self._links.with_token(self._tokens.hash(link_token))
        if link is None or not link.is_live(now):
            raise link_not_found()
        parcel = self._doorkeeper.known(self._parcels.with_id(link.parcel_id))
        if parcel is None or not self._doorkeeper.is_for(link_token, link.phone_mark, parcel):
            raise link_not_found()
        here = self._doorkeeper.find(current)
        gains = link.opened_by is None and here is not None and here.visit.standing is Standing.LINK
        if here is not None and here.parcel.id == parcel.id and not gains:
            return Entered(here.visit.standing)
        visit_id = uuid4()
        standing = link.opened(visit_id, now)
        self._links.save(link)
        self.leave(current)
        return self._enter(parcel, visit_id, standing)

    def known(self, number: Secret) -> KnownParcel | None:
        return self._doorkeeper.known(self._parcels.with_number(number))

    def known_by_id(self, parcel_id: UUID) -> KnownParcel | None:
        return self._doorkeeper.known(self._parcels.with_id(parcel_id))

    def with_the_phone(self, parcel: KnownParcel, current: Secret | None) -> Entered:
        """For whoever typed what was sent to it."""
        self.leave(current)
        return self._enter(parcel, uuid4(), Standing.OWNER, holds_the_phone=True)

    def leave(self, token: Secret | None) -> None:
        visit = self._visits.with_token(self._tokens.hash(token)) if token else None
        if visit is not None:
            self._visits.end(visit)

    def make_link(self, parcel_id: UUID, throttle: WayInThrottle) -> MadeLink:
        scope = self._policy.make_link(self._context.actor)
        parcel = self._doorkeeper.known(self._parcels.with_id(parcel_id, scope))
        if parcel is None:
            raise NotFound("Parcel not found.")
        throttle.link_made(parcel.number)
        token, now = self._tokens.new(), self._context.now()
        link = ParcelLink(
            id=uuid4(),
            parcel_id=parcel.id,
            token_hash=self._tokens.hash(token),
            phone_mark=self._tokens.mark(token, parcel.phone),
            expires_at=now + LINK_FOR,
            opened_by=None,
            created_at=now,
            updated_at=now,
        )
        self._links.add(link)
        self._audit.record(AuditRecord("buyer_link.made", Subject("parcel", parcel.id), {}))
        return MadeLink(token, link.expires_at)

    def _not_matched(self, tries: Tries, throttle: WayInThrottle) -> NotMatched | Refused:
        left = tries.was_wrong()
        if throttle.is_time_to_tell_staff():
            self._tell_staff()
        return NotMatched(left) if isinstance(left, int) else Refused(left)

    def _enter(
        self,
        parcel: KnownParcel,
        visit_id: UUID,
        standing: Standing,
        *,
        holds_the_phone: bool = False,
    ) -> Entered:
        token, now = self._tokens.new(), self._context.now()
        self._visits.add(
            Visit(
                id=visit_id,
                parcel_id=parcel.id,
                token_hash=self._tokens.hash(token),
                phone_mark=self._tokens.mark(token, parcel.phone),
                standing=standing,
                expires_at=now + (OWNER_FOR if standing is Standing.OWNER else LINK_FOR),
                created_at=now,
                updated_at=now,
                phone_checked_until=now + OWNER_FOR if holds_the_phone else None,
            )
        )
        return Entered(standing, token)


def _match(parcel: KnownParcel | None, digits: Secret) -> bool:
    return Secret(phone_suffix(parcel.phone.reveal()) if parcel else NO_DIGITS) == digits
