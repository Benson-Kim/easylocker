from collections.abc import Collection, Sequence
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from enum import Enum
from typing import Any
from uuid import UUID
from zoneinfo import ZoneInfo

from sqlalchemy import ColumnElement, Select, and_, select, true
from sqlalchemy.orm import Session, aliased

from app.features.compliance.domain.kinds import (
    RULES,
    LicenceClass,
    PaperKind,
    SubjectKind,
    VehicleKind,
    wanted_of,
)
from app.features.compliance.domain.paper import PaperStatus, RidingPapers, Vehicle
from app.features.compliance.policy import CompliancePolicy
from app.features.compliance.tables import PaperRow
from app.features.settings.queries import (
    PAPERS_CONFIRM_EVERY_DAYS,
    PAPERS_LIGHT_VEHICLE_CLASSES,
    PAPERS_MOTORCYCLE_CLASSES,
    PAPERS_MUST_LAST_DAYS,
    PAPERS_TELL_BEFORE_DAYS,
    PAPERS_THREE_WHEELER_CLASSES,
    SqlSettingValues,
)
from app.shared.errors import NotFound
from app.shared.pagination import Page, PageRequest, fetch_page
from app.shared.request_context import Actor
from app.shared.tenancy import within

__all__ = ["PaperKind", "SubjectKind"]

HERE = ZoneInfo("Africa/Nairobi")
"""The days on a paper are days in Kenya."""

CHECKED = PaperStatus.CHECKED.value
SHOWN_DIGITS = 3


def today_in_kenya(now: datetime) -> date:
    return now.astimezone(HERE).date()


def days_to_cover(session: Session, now: datetime) -> tuple[date, date]:
    """Today, and the last day that something begun now may still be on its way."""
    today = today_in_kenya(now)
    days = SqlSettingValues(session).value(PAPERS_MUST_LAST_DAYS, now)
    return today, today + timedelta(days=days)


def subjects_with(kind: PaperKind, days: Collection[date]) -> Select[tuple[UUID]]:
    """Whose checked papers of this kind cover every one of these days, to use inside another
    query. Two papers may cover them together: the old one and the one that follows it."""
    first, *others = sorted(set(days))
    statement = _in_force(select(PaperRow.subject_id), PaperRow, kind, first)
    for day in others:
        later = aliased(PaperRow)
        also = _in_force(select(later.subject_id), later, kind, day)
        statement = statement.where(PaperRow.subject_id.in_(also))
    return statement


def _in_force(
    statement: Select[Any], row: type[PaperRow], kind: PaperKind, day: date
) -> Select[Any]:
    counts = and_(
        row.kind == kind.value,
        row.status == CHECKED,
        row.valid_from <= day,
        row.valid_to >= day,
    )
    return within(statement, row, counts)


@dataclass(frozen=True)
class Licence:
    """What a customer may know: who carries, and under which number."""

    holder_name: str
    number: str


def licences_of(
    session: Session, organisations: Collection[UUID], days: Collection[date]
) -> dict[UUID, Licence]:
    """Only for those whose courier licence covers every one of these days."""
    first = min(days)
    lasting = PaperRow.subject_id.in_(subjects_with(PaperKind.COURIER_LICENCE, days))
    statement = _in_force(
        select(PaperRow.subject_id, PaperRow.holder_name, PaperRow.number),
        PaperRow,
        PaperKind.COURIER_LICENCE,
        first,
    ).where(PaperRow.subject_id.in_(organisations), lasting)
    rows = session.execute(statement.order_by(PaperRow.valid_to, PaperRow.id))
    return {found: Licence(name, number) for found, name, number in rows}


def has_paper(session: Session, kind: PaperKind, subject_id: UUID, days: Collection[date]) -> bool:
    statement = subjects_with(kind, days).where(PaperRow.subject_id == subject_id).limit(1)
    return session.scalar(statement) is not None


def papers_a_place_lacks(
    session: Session, location_id: UUID, now: datetime
) -> frozenset[PaperKind]:
    days = days_to_cover(session, now)
    return frozenset(
        kind
        for kind in wanted_of(SubjectKind.LOCATION)
        if not has_paper(session, kind, location_id, days)
    )


def classes_allowed(session: Session, now: datetime) -> dict[VehicleKind, Sequence[LicenceClass]]:
    values = SqlSettingValues(session)
    keys = {
        VehicleKind.MOTORCYCLE: PAPERS_MOTORCYCLE_CLASSES,
        VehicleKind.THREE_WHEELER: PAPERS_THREE_WHEELER_CLASSES,
        VehicleKind.LIGHT_VEHICLE: PAPERS_LIGHT_VEHICLE_CLASSES,
    }
    return {
        vehicle: [LicenceClass(name) for name in values.value(key, now)]
        for vehicle, key in keys.items()
    }


def papers_a_rider_lacks(session: Session, rider_id: UUID, now: datetime) -> tuple[str, ...]:
    """Of today. Empty for one who may carry."""
    row, today = PaperRow, today_in_kenya(now)
    theirs = and_(
        row.subject_id == rider_id,
        row.subject_kind == SubjectKind.RIDER.value,
        row.status == CHECKED,
        row.valid_from <= today,
        row.valid_to >= today,
    )
    papers = session.scalars(within(select(row), row, theirs)).all()
    by_kind = {kind: [paper for paper in papers if paper.kind == kind.value] for kind in PaperKind}
    licences = by_kind[PaperKind.RIDING_LICENCE]
    held = RidingPapers(
        classes=frozenset(LicenceClass(one) for paper in licences for one in paper.licence_classes),
        has_licence=bool(licences),
        insured=tuple(
            Vehicle(VehicleKind(paper.vehicle_kind), paper.vehicle_registration or "")
            for paper in by_kind[PaperKind.MOTOR_INSURANCE]
            if paper.covers_delivery
        ),
        without_motor=bool(by_kind[PaperKind.NO_MOTOR]),
    )
    return held.missing(dict(classes_allowed(session, now)))


class PaperState(str, Enum):
    """As of today. ENDING is in force and ends within papers.tell_before_days, with nothing
    checked that follows it. UNCONFIRMED was not looked up with its issuer for a while."""

    WAITING = "waiting"
    IN_FORCE = "in_force"
    ENDING = "ending"
    UNCONFIRMED = "unconfirmed"
    OVER = "over"
    ENDED_EARLY = "ended_early"


@dataclass(frozen=True)
class PaperFilter:
    subject_id: UUID | None = None
    subject_kind: SubjectKind | None = None
    kind: PaperKind | None = None
    state: PaperState | None = None
    owner_id: UUID | None = None


@dataclass(frozen=True)
class NeededPaper:
    """valid_to is None when nothing in force is on file. stops: without it nothing new begins."""

    kind: str
    stops: bool
    in_force: bool
    valid_to: date | None
    waiting: int


@dataclass(frozen=True)
class Needs:
    """stopped_by: what keeps new parcels away today, by the rule that quotes and riders go by."""

    items: tuple[NeededPaper, ...]
    stopped_by: tuple[str, ...]


class PaperQueries:
    def __init__(self, session: Session, policy: CompliancePolicy) -> None:
        self._session = session
        self._policy = policy

    def page(
        self, actor: Actor, wanted: PaperFilter, request: PageRequest, now: datetime
    ) -> Page[PaperRow]:
        self._policy.read(actor)
        row = PaperRow
        statement = within(select(row), row, true())
        if wanted.subject_id:
            statement = statement.where(row.subject_id == wanted.subject_id)
        if wanted.subject_kind:
            statement = statement.where(row.subject_kind == wanted.subject_kind.value)
        if wanted.kind:
            statement = statement.where(row.kind == wanted.kind.value)
        if wanted.owner_id:
            statement = statement.where(row.owner_id == wanted.owner_id)
        if wanted.state:
            statement = statement.where(self._is(wanted.state, now))
        return fetch_page(
            self._session,
            statement,
            request,
            created_at=row.created_at,
            row_id=row.id,
        )

    def _is(self, state: PaperState, now: datetime) -> ColumnElement[bool]:
        row, today = PaperRow, today_in_kenya(now)
        values = SqlSettingValues(self._session)
        now_in_force = and_(row.status == CHECKED, row.valid_to >= today)
        if state is PaperState.WAITING:
            return row.status == PaperStatus.WAITING.value
        if state is PaperState.IN_FORCE:
            return now_in_force
        if state is PaperState.OVER:
            return and_(row.status == CHECKED, row.valid_to < today)
        if state is PaperState.ENDED_EARLY:
            return row.status.in_([PaperStatus.REFUSED.value, PaperStatus.WITHDRAWN.value])
        if state is PaperState.UNCONFIRMED:
            days = values.value(PAPERS_CONFIRM_EVERY_DAYS, now)
            at_source = [kind.value for kind, rule in RULES.items() if rule.at_source]
            looked_up = row.last_confirmed_at > now - timedelta(days=days)
            return and_(now_in_force, row.kind.in_(at_source), ~looked_up)
        last = today + timedelta(days=values.value(PAPERS_TELL_BEFORE_DAYS, now))
        follows = aliased(PaperRow)
        next_one = within(
            select(follows.id),
            follows,
            and_(
                follows.subject_id == row.subject_id,
                follows.kind == row.kind,
                follows.status == CHECKED,
                follows.valid_to > row.valid_to,
            ),
        ).correlate(row)
        return and_(now_in_force, row.valid_to <= last, ~next_one.exists())

    def one(self, actor: Actor, paper_id: UUID) -> PaperRow:
        self._policy.read(actor)
        statement = within(select(PaperRow), PaperRow, PaperRow.id == paper_id)
        row: PaperRow | None = self._session.scalars(
            statement.execution_options(populate_existing=True)
        ).one_or_none()
        if row is None:
            raise NotFound("Paper not found.")
        return row

    def needs(self, actor: Actor, kind: SubjectKind, subject_id: UUID, now: datetime) -> Needs:
        """Everything that should be on file for one subject, and whether it is. A rider who walks
        or cycles needs only the paper that says so."""
        self._policy.read(actor)
        today, row = today_in_kenya(now), PaperRow
        papers = self._session.scalars(
            within(select(row), row, and_(row.subject_id == subject_id, row.valid_to >= today))
        ).all()
        without_motor = any(
            paper.kind == PaperKind.NO_MOTOR.value
            and paper.status == CHECKED
            and paper.valid_from <= today
            for paper in papers
        )
        found = []
        for wanted in (PaperKind.NO_MOTOR,) if without_motor else wanted_of(kind):
            mine = [paper for paper in papers if paper.kind == wanted.value]
            current = [
                paper.valid_to
                for paper in mine
                if paper.status == CHECKED and paper.valid_from <= today
            ]
            found.append(
                NeededPaper(
                    kind=wanted.value,
                    stops=RULES[wanted].stops,
                    in_force=bool(current),
                    valid_to=max(current, default=None),
                    waiting=sum(paper.status == PaperStatus.WAITING.value for paper in mine),
                )
            )
        if kind is SubjectKind.RIDER:
            stopped_by = papers_a_rider_lacks(self._session, subject_id, now)
        else:
            stopped_by = tuple(paper.kind for paper in found if paper.stops and not paper.in_force)
        return Needs(tuple(found), stopped_by)


def shown_number(row: PaperRow) -> str:
    """A courier licence is printed on every label. The papers of people and shops are not."""
    if row.subject_kind == SubjectKind.ORGANISATION.value:
        return row.number
    end = row.number[-SHOWN_DIGITS:] if len(row.number) >= 2 * SHOWN_DIGITS else ""
    return f"…{end}"
