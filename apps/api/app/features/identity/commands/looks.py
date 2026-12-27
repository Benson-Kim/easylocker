from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Protocol
from uuid import UUID

from app.features.identity.domain.staff_notice import StaffNotice, StaffNoticeKind
from app.features.identity.ports import StaffNotices, Users
from app.shared.access import Permission
from app.shared.errors import TooManyRequests
from app.shared.limits import Limit, RateLimiter
from app.shared.ports import AuditRecord, AuditTrail, Subject
from app.shared.request_context import RequestContext

HOUR = timedelta(hours=1)
SAME_PARCEL = Limit("staff.looks.parcel", 1, HOUR)
SAME_PARCEL_AGAIN = Limit("staff.looks.parcel_again", 30, HOUR)
"""A page loads its parcel again after every step. That is still one caller."""


@dataclass(frozen=True)
class LookRules:
    """In an hour, for one person: how many looks tell a colleague, and how many are the most."""

    tell_after: int
    at_most: int


class ManyLooks:
    """Tells the others that somebody opened far more than the work needs, once an hour."""

    def __init__(
        self,
        context: RequestContext,
        users: Users,
        notices: StaffNotices,
        audit: AuditTrail,
        tell: Callable[[UUID], None],
    ) -> None:
        self._context = context
        self._users = users
        self._notices = notices
        self._audit = audit
        self._tell = tell

    def notice(self, person_id: UUID, looks: int) -> None:
        now, kind = self._context.now(), StaffNoticeKind.MANY_PARCELS
        self._users.hold(person_id)
        if self._notices.was_told(kind, person_id, now - HOUR):
            return
        notice = StaffNotice.about(kind, person_id, now)
        self._notices.add(notice)
        self._audit.record(
            AuditRecord(
                "staff.many_parcels",
                Subject("staff_notice", notice.id),
                {"person_id": str(person_id), "looks": looks},
                version=notice.version,
            )
        )
        self._tell(person_id)


class TellsOthers(Protocol):
    def __call__(self, context: RequestContext, person_id: UUID, looks: int) -> None: ...


class Looks:
    """How much one person of the staff looks at, over all their sessions and all servers. The
    others hear of it long before anything is refused, so that nobody who helps callers is stopped
    without warning. What they already have open goes on."""

    def __init__(
        self,
        limiter: RateLimiter,
        rules: Callable[[datetime], LookRules],
        tell_others: TellsOthers,
    ) -> None:
        self._limiter = limiter
        self._rules = rules
        self._tell_others = tell_others

    def count(self, context: RequestContext, parcel_id: UUID | None) -> None:
        actor = context.actor
        if actor.id is None or Permission.PARCELS_READ not in actor.access.everywhere:
            return
        me = str(actor.id)
        if parcel_id is not None and self._has_it_open(f"{me}:{parcel_id}"):
            return
        rules = self._rules(context.now())
        tell_after = min(rules.tell_after, rules.at_most)
        if self._limiter.wait_for(Limit("staff.looks.told", tell_after, HOUR), me) is not None:
            self._tell_others(context, actor.id, tell_after)
        wait = self._limiter.wait_for(Limit("staff.looks", rules.at_most, HOUR), me)
        if wait is not None:
            raise TooManyRequests(
                wait,
                "You opened as many parcels as one person may in an hour, and your colleagues"
                " know. Go on later. If somebody is waiting, ask a colleague to look.",
                code="too_many_parcels",
            )

    def _has_it_open(self, whose: str) -> bool:
        first = self._limiter.wait_for(SAME_PARCEL, whose) is None
        return not first and self._limiter.wait_for(SAME_PARCEL_AGAIN, whose) is None
