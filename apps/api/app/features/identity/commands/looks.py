from collections.abc import Callable, Collection
from dataclasses import dataclass
from datetime import datetime, timedelta
from functools import partial
from typing import Protocol
from uuid import UUID, uuid4

from app.features.identity.domain.staff_notice import StaffNotice, StaffNoticeKind
from app.features.identity.ports import StaffNotices, Users
from app.shared.access import Permission
from app.shared.errors import TooManyRequests
from app.shared.limits import Limit, RateLimiter
from app.shared.ports import AuditRecord, AuditTrail, Subject
from app.shared.request_context import Actor, RequestContext

HOUR, DAY = timedelta(hours=1), timedelta(days=1)
SAME_PARCEL_AGAIN = Limit("staff.looks.parcel_again", 30, HOUR)
"""A page loads its parcel again after every step. That is still one caller."""


@dataclass(frozen=True)
class LookRule:
    """For one person: how many looks tell the others, and how many are the most."""

    tell_after: int
    at_most: int


@dataclass(frozen=True)
class LookRules:
    in_an_hour: LookRule
    in_a_day: LookRule


class ManyLooks:
    """Tells the others that somebody saw far more than the work needs, once in each time."""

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

    def notice(self, person_id: UUID, looks: int, *, in_a_day: bool) -> None:
        now, kind, since = self._context.now(), StaffNoticeKind.MANY_PARCELS, HOUR
        if in_a_day:
            kind, since = StaffNoticeKind.MANY_PARCELS_IN_A_DAY, DAY
        self._users.hold(person_id)
        if self._notices.was_told(kind, person_id, now - since):
            return
        notice = StaffNotice.about(kind, person_id, now)
        self._notices.add(notice)
        self._audit.record(
            AuditRecord(
                f"staff.{kind.value}",
                Subject("staff_notice", notice.id),
                {"person_id": str(person_id), "looks": looks},
                version=notice.version,
            )
        )
        self._tell(person_id)


class TellsOthers(Protocol):
    def __call__(
        self, context: RequestContext, person_id: UUID, looks: int, *, in_a_day: bool
    ) -> None: ...


Afterwards = Callable[[Callable[[], None]], None]


def _now(tell: Callable[[], None]) -> None:
    tell()


class Looks:
    """How many buyers one person of the staff sees, over all their sessions and all servers. A
    list counts each name on it, an opened parcel counts one, and its phone number one more. The
    same one again within the hour is free. The others hear of it long before anything is refused,
    so that nobody who helps callers is stopped without warning.

    Names are counted after they were read and before they are sent, so nothing is shown that was
    not counted. What was refused is not remembered: asking for it again is refused again."""

    def __init__(
        self,
        limiter: RateLimiter,
        rules: Callable[[datetime], LookRules],
        tell_others: TellsOthers,
    ) -> None:
        self._limiter = limiter
        self._rules = rules
        self._tell_others = tell_others

    def is_counted(self, actor: Actor) -> bool:
        return actor.id is not None and Permission.PARCELS_READ in actor.access.everywhere

    def open_parcel(self, context: RequestContext, parcel_id: UUID) -> None:
        if not self._see(context, [f"parcel:{parcel_id}"]):
            whose = f"{context.actor.id}:{parcel_id}"
            if self._limiter.wait_for(SAME_PARCEL_AGAIN, whose) is not None:
                self._see(context, [f"again:{uuid4()}"])

    def show_number(self, context: RequestContext, parcel_id: UUID) -> None:
        self._see(context, [f"number:{parcel_id}"])

    def show_names(
        self,
        context: RequestContext,
        parcel_ids: Collection[UUID],
        search: str | None,
        afterwards: Afterwards,
    ) -> None:
        """A search that finds nobody counts as well: it says that somebody is no buyer. The caller
        is still reading, so the others are told afterwards."""
        shown = [f"parcel:{parcel_id}" for parcel_id in parcel_ids]
        self._see(context, shown or ([f"search:{search}"] if search else []), afterwards)

    def _see(
        self, context: RequestContext, what: Collection[str], afterwards: Afterwards = _now
    ) -> bool:
        """Whether any of it was new."""
        actor = context.actor
        if actor.id is None or not what or not self.is_counted(actor):
            return True
        rules = self._rules(context.now())
        both = (rules.in_an_hour, HOUR), (rules.in_a_day, DAY)
        limits = [Limit("staff.looks", rule.at_most, per) for rule, per in both]
        sight = self._limiter.see(limits, str(actor.id), what)
        for (rule, per), seen in zip(both, sight.seen, strict=True):
            line = min(rule.tell_after, rule.at_most)
            if sight.new and seen > line:
                afterwards(partial(self._tell_others, context, actor.id, line, in_a_day=per is DAY))
        if sight.wait is not None:
            raise TooManyRequests(
                sight.wait,
                "You saw as many buyers as one person may for now, and your colleagues know. Go on"
                " later, or look for one parcel by its number. If somebody is waiting, ask a"
                " colleague to look.",
                code="too_many_parcels",
            )
        return sight.new > 0
