from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, timedelta
from uuid import UUID

from app.features.messages.commands.telling import Draft, Telling
from app.features.messages.domain.kinds import Kind
from app.features.messages.domain.message import About
from app.features.messages.ports import (
    LateRules,
    LateRulesInForce,
    MovingParcel,
    ParcelsToTellAbout,
    ToldDays,
)
from app.shared.request_context import RequestContext

TELL_LAST_DAY_BEFORE = timedelta(hours=24)
NOT_RIGHT_AFTER_ARRIVAL = timedelta(hours=12)


@dataclass(frozen=True)
class _Late:
    parcel: MovingParcel
    new_day: date
    notices: int


class Planning:
    """Decides which messages a parcel's own story calls for. It reads the parcel as it is now, so
    it may run late, twice or out of order."""

    def __init__(
        self,
        context: RequestContext,
        parcels: ParcelsToTellAbout,
        told: ToldDays,
        telling: Telling,
        rules: LateRulesInForce,
    ) -> None:
        self._context = context
        self._parcels = parcels
        self._told = told
        self._telling = telling
        self._rules = rules

    def follow(self, parcel_id: UUID) -> None:
        news = self._parcels.news(parcel_id)
        if news is None:
            return
        about = About(parcel_id=parcel_id, seller_id=news.seller_id)
        if news.goes_back:
            if self._parcels.was_told(parcel_id):
                self._telling.tell(Draft(f"going_back:{parcel_id}", Kind.GOING_BACK, about))
        elif news.is_there:
            self._parcels.ask_for_code(parcel_id)
            if news.pays_seller:
                self._telling.tell(Draft(f"pay_seller:{parcel_id}", Kind.PAY_SELLER, about))
        elif news.is_on_its_way:
            self._telling.tell(Draft(f"coming:{parcel_id}", Kind.COMING, about))

    def announce_last_days(self) -> int:
        """A day that moves is announced again."""
        now, told = self._context.now(), 0
        for waiting in self._parcels.last_days(now, now + TELL_LAST_DAY_BEFORE):
            if now - waiting.arrived_at < NOT_RIGHT_AFTER_ARRIVAL:
                continue
            key = f"last_day:{waiting.parcel_id}:{waiting.deadline:%Y-%m-%d}"
            about = About(parcel_id=waiting.parcel_id, seller_id=waiting.seller_id)
            told += self._telling.tell(Draft(key, Kind.LAST_DAY, about)) is not None
        return told

    def announce_late(self) -> int:
        """One message for each buyer of a seller and one for the seller, however many parcels.
        Each says a new day, and nothing more is said before that day is over as well."""
        now = self._context.now()
        late = self._late(self._rules.late_at(now))
        by_buyer: dict[tuple[UUID, str], list[_Late]] = defaultdict(list)
        by_seller: dict[UUID, list[_Late]] = defaultdict(list)
        for item in late:
            by_buyer[item.parcel.seller_id, item.parcel.phone.reveal()].append(item)
            by_seller[item.parcel.seller_id].append(item)
        told = 0
        for (seller_id, _), items in by_buyer.items():
            told += self._tell_late(Kind.LATE, seller_id, items, None)
        for seller_id, items in by_seller.items():
            nobody: Sequence[UUID | None] = (None,)
            for person_id in self._parcels.people_to_tell(seller_id) or nobody:
                told += self._tell_late(Kind.LATE_TO_BUYERS, seller_id, items, person_id)
        return told

    def _late(self, rules: LateRules) -> list[_Late]:
        now, late = self._context.now(), []
        moving = list(self._parcels.on_the_way())
        told = self._told.last_told([parcel.parcel_id for parcel in moving], Kind.LATE)
        for parcel in moving:
            first = rules.pace.expected(parcel.left_at, rules.calendar)
            day, notices = told.get(parcel.parcel_id, (first, 0))
            if notices >= rules.most_notices:
                continue
            if rules.pace.is_late(max(day, first), now, rules.calendar, is_out=parcel.is_out):
                new_day = rules.pace.new_day(now, rules.calendar, is_out=parcel.is_out)
                late.append(_Late(parcel, new_day, notices))
        return late

    def _tell_late(
        self, kind: Kind, seller_id: UUID, items: Sequence[_Late], person_id: UUID | None
    ) -> int:
        ids = sorted(item.parcel.parcel_id for item in items)
        day = max(item.new_day for item in items)
        about = About(ids[0], tuple(ids[1:]), seller_id, person_id)
        whose = person_id or ids[0]
        key = f"{kind.value}:{whose}:{day:%Y-%m-%d}:{self._context.now():%Y-%m-%d}"
        return self._telling.tell(Draft(key, kind, about, {"day": day})) is not None
