from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any
from uuid import UUID, uuid4

from app.shared.errors import Conflict, Forbidden, StaleVersion, ValidationFailed


class HoldScope(str, Enum):
    """PLACE is what lies there. EVERYTHING is every parcel of everybody."""

    PARCEL = "parcel"
    SELLER = "seller"
    PLACE = "place"
    EVERYTHING = "everything"


@dataclass(frozen=True)
class Held:
    """A parcel as a hold can cover it. place_id is where it lies now."""

    parcel_id: UUID
    seller_id: UUID
    place_id: UUID | None = None


class Grounds(str, Enum):
    DRUGS = "drugs"
    WEAPON = "weapon"
    STOLEN = "stolen"
    FAKE = "fake"
    WILDLIFE = "wildlife"
    FRAUD = "fraud"
    DANGER = "danger"
    ASKED_BY_AUTHORITY = "asked_by_authority"
    OTHER = "other"


class HoldStatus(str, Enum):
    """ASKED stops nothing yet. PLACED does, and still needs its second person. HANDED_OVER means
    that an authority has the goods and that nobody has been told yet."""

    ASKED = "asked"
    PLACED = "placed"
    AGREED = "agreed"
    HANDED_OVER = "handed_over"
    DECLINED = "declined"
    LIFTED = "lifted"
    CLOSED = "closed"


IN_FORCE = frozenset({HoldStatus.PLACED, HoldStatus.AGREED, HoldStatus.HANDED_OVER})
OPEN = IN_FORCE | {HoldStatus.ASKED}


class WayOut(str, Enum):
    LIFT = "lift"
    HAND_OVER = "hand_over"


class HoldStep(str, Enum):
    PLACED = "placed"
    AGREED = "agreed"
    DECLINED = "declined"
    REVIEWED = "reviewed"
    ASKED_TO_LIFT = "asked_to_lift"
    ASKED_TO_HAND_OVER = "asked_to_hand_over"
    TAKEN_BACK = "taken_back"
    LIFTED = "lifted"
    HANDED_OVER = "handed_over"
    TOLD = "told"


class PaperShown(str, Enum):
    COURT_ORDER = "court_order"
    WARRANT = "warrant"
    WRITTEN_DEMAND = "written_demand"
    NONE = "none"


@dataclass(frozen=True)
class Authority:
    """Who takes the goods, and on what paper. Anybody can wear a uniform, so somebody calls the
    station, on a number that did not come from the officer, and names who confirmed it there."""

    officer_name: str = field(repr=False)
    officer_number: str = field(repr=False)
    station: str
    paper: PaperShown
    paper_number: str | None = field(repr=False)
    confirmed_by: str | None = field(repr=False)
    goods_list_reference: str
    taken_against_our_will: bool = False

    def __post_init__(self) -> None:
        if self.taken_against_our_will:
            return
        if self.paper is PaperShown.NONE or not self.paper_number:
            raise ValidationFailed(
                "Nothing is given without a paper and its number. If they took it all the same,"
                " say so.",
                code="paper_needed",
            )
        if not self.confirmed_by:
            raise ValidationFailed(
                "Call the station on a number you looked up yourself, and write down who confirmed"
                " it.",
                code="station_not_asked",
            )


@dataclass(frozen=True)
class AskedWayOut:
    way: WayOut
    asked_by: UUID
    asked_at: datetime
    authority: Authority | None = None
    may_tell: bool = True


@dataclass
class Hold:
    """What it covers does not move, whatever a clock says, until two people end it."""

    id: UUID
    scope: HoldScope
    subject_id: UUID | None
    grounds: Grounds
    status: HoldStatus
    placed_by: UUID
    in_force_since: datetime | None
    agreed_by: UUID | None
    due_at: datetime
    way_out: AskedWayOut | None
    ended_by: UUID | None
    ended_at: datetime | None
    told_by: UUID | None
    version: int
    created_at: datetime
    updated_at: datetime

    @classmethod
    def place(
        cls,
        scope: HoldScope,
        subject_id: UUID | None,
        grounds: Grounds,
        by: UUID,
        agree_within: timedelta,
        now: datetime,
    ) -> "Hold":
        """One person can stop one parcel at once, because every minute may count and it costs
        little. All that stops more waits for a second person."""
        if (subject_id is None) != (scope is HoldScope.EVERYTHING):
            raise ValidationFailed("Say what to hold.", code="subject_needed")
        at_once = scope is HoldScope.PARCEL
        return cls(
            id=uuid4(),
            scope=scope,
            subject_id=subject_id,
            grounds=grounds,
            status=HoldStatus.PLACED if at_once else HoldStatus.ASKED,
            placed_by=by,
            in_force_since=now if at_once else None,
            agreed_by=None,
            due_at=now + agree_within,
            way_out=None,
            ended_by=None,
            ended_at=None,
            told_by=None,
            version=1,
            created_at=now,
            updated_at=now,
        )

    @property
    def is_in_force(self) -> bool:
        return self.status in IN_FORCE

    def require_version(self, expected: int) -> None:
        if self.version != expected:
            raise StaleVersion

    def agree(self, by: UUID, review_every: timedelta, now: datetime) -> None:
        self._require(HoldStatus.ASKED, HoldStatus.PLACED)
        if self.status is HoldStatus.ASKED and self.due_at <= now:
            raise Conflict("This request is too old. Ask again.", code="approval_expired")
        _require_another(by, self.placed_by)
        self.status, self.agreed_by = HoldStatus.AGREED, by
        self.in_force_since = self.in_force_since or now
        self.due_at = now + review_every
        self._touch(now)

    def decline(self, by: UUID, now: datetime) -> None:
        """A request may be taken back by whoever made it. What stops a parcel already needs
        somebody else, or one person could stop it and let it go again unseen."""
        self._require(HoldStatus.ASKED, HoldStatus.PLACED)
        if self.status is HoldStatus.PLACED:
            _require_another(by, self.placed_by)
        self._end(
            HoldStatus.DECLINED if self.status is HoldStatus.ASKED else HoldStatus.LIFTED, by, now
        )

    def lapse(self, now: datetime) -> None:
        """Nobody agreed to the request in time."""
        self._require(HoldStatus.ASKED)
        self.status, self.ended_at = HoldStatus.DECLINED, now
        self._touch(now)

    def review(self, review_every: timedelta, now: datetime) -> None:
        self._require(HoldStatus.AGREED, HoldStatus.HANDED_OVER)
        self.due_at = now + review_every
        self._touch(now)

    def ask_way_out(self, asked: AskedWayOut) -> None:
        self._require(HoldStatus.AGREED)
        if self.way_out is not None:
            raise Conflict(
                "Somebody asked to end this hold already. Agree to that, or take it back.",
                code="way_out_already_asked",
            )
        if asked.way is WayOut.HAND_OVER and self.scope is not HoldScope.PARCEL:
            raise Conflict(
                "Goods are handed over one parcel at a time. Hold that parcel by itself.",
                code="one_parcel_at_a_time",
            )
        self.way_out = asked
        self._touch(asked.asked_at)

    def take_back_way_out(self, now: datetime) -> None:
        self._way_out()
        self.way_out = None
        self._touch(now)

    def agree_way_out(self, by: UUID, review_every: timedelta, now: datetime) -> None:
        asked = self._way_out()
        _require_another(by, asked.asked_by)
        if asked.way is WayOut.LIFT:
            self._end(HoldStatus.LIFTED, by, now)
        elif asked.may_tell:
            self._end(HoldStatus.CLOSED, by, now)
        else:
            self.status, self.ended_by = HoldStatus.HANDED_OVER, by
            self.due_at = now + review_every
            self._touch(now)

    def tell(self, by: UUID, now: datetime) -> None:
        """From now on both sides may know that an authority has the goods."""
        self._require(HoldStatus.HANDED_OVER)
        self.status, self.told_by, self.ended_at = HoldStatus.CLOSED, by, now
        self._touch(now)

    def snapshot(self) -> dict[str, Any]:
        return {
            "scope": self.scope.value,
            "subject_id": str(self.subject_id) if self.subject_id else None,
            "grounds": self.grounds.value,
            "status": self.status.value,
            "way_out": self.way_out.way.value if self.way_out else None,
        }

    def _way_out(self) -> AskedWayOut:
        self._require(HoldStatus.AGREED)
        if self.way_out is None:
            raise Conflict("Nobody asked to end this hold.", code="nothing_asked")
        return self.way_out

    def _require(self, *statuses: HoldStatus) -> None:
        if self.status not in statuses:
            raise Conflict(f"This hold is {self.status.value}.", code="hold_status")

    def _end(self, status: HoldStatus, by: UUID, now: datetime) -> None:
        self.status, self.ended_by, self.ended_at = status, by, now
        self._touch(now)

    def _touch(self, now: datetime) -> None:
        self.version += 1
        self.updated_at = now


def already_on_hold() -> Conflict:
    return Conflict("This is on hold already, or somebody asked for it.", code="already_on_hold")


def _require_another(by: UUID, first: UUID) -> None:
    if by == first:
        raise Forbidden("Somebody else has to agree to this.", code="second_person_needed")
