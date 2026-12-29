from collections.abc import Callable, Collection, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Literal
from uuid import UUID

from sqlalchemy import ColumnElement, and_, exists, false, func, or_, select, true
from sqlalchemy.orm import Session, aliased

from app.features.messages.domain.failure import Unsent
from app.features.messages.domain.kinds import CODES, COLLECTION_CODES, FOR_THE_RECIPIENT, Kind
from app.features.messages.domain.message import (
    GIVEN_WHOLE,
    WARNED,
    AttemptStatus,
    MessageStatus,
    SentTo,
)
from app.features.messages.policy import MessagePolicy
from app.features.messages.tables import (
    MessageAttemptRow,
    MessageOutageRow,
    MessagePreferenceRow,
    MessageRouteRow,
    MessageRow,
)
from app.shared.pagination import Page, PageRequest, fetch_page
from app.shared.request_context import Actor
from app.shared.secret import Secret
from app.shared.tenancy import within

SHOWN_TO_A_RECIPIENT = 20
QUICK = timedelta(minutes=10)
"""How soon a message has to be there to count as delivered in time."""
_CODES = [kind.value for kind in CODES - {Kind.PHONE_CHECK}]
_RECIPIENTS = [kind.value for kind in FOR_THE_RECIPIENT]


@dataclass(frozen=True)
class AttemptCard:
    provider: str
    status: str
    because: str | None
    sent_to: SentTo
    parts: int | None
    started_at: datetime
    answered_at: datetime | None
    reported_at: datetime | None


@dataclass(frozen=True)
class MessageCard:
    """`text` is empty for a message with a code."""

    id: UUID
    kind: str
    parcel_id: UUID | None
    audience: str
    language: str
    template_version: int | None
    status: str
    unsent: str | None
    text: str | None
    created_at: datetime
    not_before: datetime
    delivered_at: datetime | None
    attempts: Sequence[AttemptCard]


@dataclass(frozen=True)
class RouteCard:
    provider: str
    handed_over: int
    delivered: int
    not_delivered: int
    no_report: int
    refused: int
    is_resting: bool
    is_distrusted: bool
    because: str | None


@dataclass(frozen=True)
class MessageSummary:
    """Of the messages asked for since `since`. `slow` were not there within ten minutes, whatever
    became of them later. Those younger than that are not judged yet."""

    since: datetime
    asked_for: int
    delivered: int
    not_delivered: int
    unknown: int
    waiting: int
    judged: int
    slow: int
    nothing_gets_out_since: datetime | None
    routes: Sequence[RouteCard]


@dataclass(frozen=True)
class SentCard:
    kind: str
    sent_at: datetime


def _about(parcel_id: UUID) -> ColumnElement[bool]:
    return or_(MessageRow.parcel_id == parcel_id, MessageRow.also_about.contains([parcel_id]))


CorrectedAt = Callable[[Collection[UUID]], Mapping[UUID, datetime]]
"""When the number of the recipient of each parcel was last corrected, if it was."""


class MessageQueries:
    def __init__(self, session: Session, policy: MessagePolicy, corrected_at: CorrectedAt) -> None:
        self._session = session
        self._policy = policy
        self._corrected_at = corrected_at

    def of_parcel(self, actor: Actor, parcel_id: UUID, request: PageRequest) -> Page[MessageCard]:
        self._policy.read(actor)
        return self._page(_about(parcel_id), request)

    def page(
        self, actor: Actor, status: MessageStatus | None, kind: Kind | None, request: PageRequest
    ) -> Page[MessageCard]:
        self._policy.read(actor)
        wanted: list[ColumnElement[bool]] = [true()]
        if status is not None:
            wanted.append(MessageRow.status == status.value)
        if kind is not None:
            wanted.append(MessageRow.kind == kind.value)
        return self._page(and_(*wanted), request)

    def _page(self, wanted: ColumnElement[bool], request: PageRequest) -> Page[MessageCard]:
        found = fetch_page(
            self._session,
            within(select(MessageRow), MessageRow, wanted),
            request,
            created_at=MessageRow.created_at,
            row_id=MessageRow.id,
        )
        tried = MessageAttemptRow.message_id.in_([row.id for row in found.items])
        attempts: dict[UUID, list[MessageAttemptRow]] = {}
        for row in self._session.scalars(
            within(select(MessageAttemptRow), MessageAttemptRow, tried).order_by(
                MessageAttemptRow.number
            )
        ):
            attempts.setdefault(row.message_id, []).append(row)
        corrected = self._corrected_at({row.parcel_id for row in found.items if row.parcel_id})
        cards = [
            _card(row, attempts.get(row.id, []), corrected.get(row.parcel_id or row.id))
            for row in found.items
        ]
        return Page(cards, found.next_cursor)

    def summary(
        self, actor: Actor, since: datetime, now: datetime, providers: Sequence[str]
    ) -> MessageSummary:
        self._policy.read(actor)
        row = MessageRow
        due = and_(row.not_before <= now - QUICK, row.status != MessageStatus.WITHDRAWN.value)
        in_time = and_(row.delivered_at.is_not(None), row.delivered_at <= row.not_before + QUICK)

        def counted(*conditions: ColumnElement[bool]) -> ColumnElement[int]:
            return func.count().filter(*conditions)

        found = self._session.execute(
            within(
                select(
                    counted(row.status != MessageStatus.WITHDRAWN.value).label("asked_for"),
                    counted(row.status == MessageStatus.DELIVERED.value).label("delivered"),
                    counted(row.status == MessageStatus.NOT_DELIVERED.value).label("not_delivered"),
                    counted(row.status == MessageStatus.UNKNOWN.value).label("unknown"),
                    counted(row.status == MessageStatus.WAITING.value).label("waiting"),
                    counted(due).label("judged"),
                    counted(due, func.coalesce(~in_time, true())).label("slow"),
                ),
                row,
                row.created_at >= since,
            )
        ).one()
        return MessageSummary(
            since=since,
            asked_for=found.asked_for,
            delivered=found.delivered,
            not_delivered=found.not_delivered,
            unknown=found.unknown,
            waiting=found.waiting,
            judged=found.judged,
            slow=found.slow,
            nothing_gets_out_since=self._outage_since(),
            routes=self._routes(since, now, providers),
        )

    def _outage_since(self) -> datetime | None:
        return nothing_gets_out_since(self._session)

    def _routes(self, since: datetime, now: datetime, providers: Sequence[str]) -> list[RouteCard]:
        row = MessageAttemptRow
        counts = {
            (provider, status): count
            for provider, status, count in self._session.execute(
                within(
                    select(row.provider, row.status, func.count()), row, row.started_at >= since
                ).group_by(row.provider, row.status)
            )
        }
        known = {route.provider: route for route in self._session.scalars(select(MessageRouteRow))}
        names = [*providers, *sorted({name for name, _ in counts} - set(providers))]
        cards = []
        for name in names:
            route = known.get(name)
            rests, distrusted = (
                (route.rests_until, route.distrusted_until) if route else (None, None)
            )
            of = {status: counts.get((name, status.value), 0) for status in AttemptStatus}
            cards.append(
                RouteCard(
                    provider=name,
                    handed_over=sum(of.values()) - of[AttemptStatus.REFUSED],
                    delivered=of[AttemptStatus.DELIVERED],
                    not_delivered=of[AttemptStatus.FAILED],
                    no_report=of[AttemptStatus.UNKNOWN],
                    refused=of[AttemptStatus.REFUSED],
                    is_resting=rests is not None and now < rests,
                    is_distrusted=distrusted is not None and now < distrusted,
                    because=route.because if route else None,
                )
            )
        return cards


def _card(
    row: MessageRow, attempts: Sequence[MessageAttemptRow], corrected_at: datetime | None
) -> MessageCard:
    return MessageCard(
        id=row.id,
        kind=row.kind,
        parcel_id=row.parcel_id,
        audience="recipient" if row.kind in _RECIPIENTS else "person",
        language=row.language,
        template_version=row.template_version,
        status=row.status,
        unsent=row.unsent,
        text=row.text,
        created_at=row.created_at,
        not_before=row.not_before,
        delivered_at=row.delivered_at,
        attempts=[_attempt_card(item, _sent_to(row, item, corrected_at)) for item in attempts],
    )


def _sent_to(
    message: MessageRow, attempt: MessageAttemptRow, corrected_at: datetime | None
) -> SentTo:
    """In words. Digits of a phone beside a parcel number are half of the key to its page."""
    if message.kind in _RECIPIENTS:
        is_earlier = corrected_at is not None and attempt.started_at < corrected_at
        return SentTo.EARLIER_RECIPIENT if is_earlier else SentTo.RECIPIENT
    return SentTo.SELLER if message.seller_id else SentTo.PERSON


def _attempt_card(row: MessageAttemptRow, sent_to: SentTo) -> AttemptCard:
    return AttemptCard(
        provider=row.provider,
        status=row.status,
        because=row.because,
        sent_to=sent_to,
        parts=row.parts,
        started_at=row.started_at,
        answered_at=row.answered_at,
        reported_at=row.reported_at,
    )


def sent_to_recipient(
    session: Session, parcel_id: UUID, *, since: datetime | None = None
) -> list[SentCard]:
    """What really went out to the recipient of this parcel, the newest first. `since` leaves out
    what an earlier number got. The caller has checked that the parcel is theirs."""
    row, attempt = MessageRow, MessageAttemptRow
    left = attempt.status.not_in([AttemptStatus.REFUSED.value, AttemptStatus.SENDING.value])
    sent = func.max(attempt.started_at)
    statement = (
        select(row.kind, sent.label("sent_at"))
        .join(attempt, attempt.message_id == row.id)
        .where(row.kind.in_(_RECIPIENTS), left, _started_since(since))
        .group_by(row.id, row.kind)
        .order_by(sent.desc(), row.id)
        .limit(SHOWN_TO_A_RECIPIENT)
    )
    found = session.execute(within(within(statement, row, _about(parcel_id)), attempt, true()))
    return [SentCard(kind, sent_at) for kind, sent_at in found]


def was_sent_a_code(session: Session, parcel_id: UUID, *, besides: UUID) -> bool:
    """Whether the recipient was sent another code before, so that they know of two."""
    row = MessageRow
    earlier = and_(
        row.parcel_id == parcel_id,
        row.kind.in_([kind.value for kind in COLLECTION_CODES]),
        row.grant_id != besides,
        row.status != MessageStatus.WITHDRAWN.value,
    )
    return session.scalar(within(select(row.id), row, earlier).limit(1)) is not None


@dataclass(frozen=True)
class Heard:
    """What the recipients of some parcels were sent, as far as anybody knows. A message that
    failed, that nobody reported on in time or that went to an earlier number does not count."""

    whole_number: Collection[UUID]
    warning: Collection[UUID]


def heard_by_recipients(
    session: Session, parcel_ids: Collection[UUID], corrected_at: Mapping[UUID, datetime]
) -> Heard:
    row, attempt = MessageRow, MessageAttemptRow
    came = [AttemptStatus.ACCEPTED.value, AttemptStatus.DELIVERED.value]
    statement = (
        select(row.fields[GIVEN_WHOLE], row.fields[WARNED], attempt.started_at)
        .join(attempt, attempt.message_id == row.id)
        .where(row.kind.in_(_RECIPIENTS), attempt.status.in_(came))
    )
    about = or_(*(_about(parcel_id) for parcel_id in parcel_ids), false())
    heard: tuple[set[UUID], set[UUID]] = set(), set()
    for whole, warned, sent_at in session.execute(
        within(within(statement, row, about), attempt, true())
    ):
        for known, ids in zip(heard, (whole, warned), strict=True):
            known.update(
                parcel_id
                for parcel_id in map(UUID, ids or ())
                if parcel_id not in corrected_at or sent_at >= corrected_at[parcel_id]
            )
    return Heard(*heard)


def _started_since(since: datetime | None) -> ColumnElement[bool]:
    return true() if since is None else MessageAttemptRow.started_at >= since


def was_told(session: Session, parcel_id: UUID) -> bool:
    return bool(sent_to_recipient(session, parcel_id))


def reached_nobody(session: Session, parcel_id: UUID) -> bool:
    """Whether a message about this parcel failed and nothing later reached the same person. A
    code that nobody knows about counts as failed, any other text does not."""
    failed, later = MessageRow, aliased(MessageRow)
    lost = or_(
        failed.status == MessageStatus.NOT_DELIVERED.value,
        and_(failed.status == MessageStatus.UNKNOWN.value, failed.kind.in_(_CODES)),
    )
    made_up_for = within(
        select(later.id).where(
            later.status == MessageStatus.DELIVERED.value,
            later.person_id.is_not_distinct_from(failed.person_id),
            later.created_at >= failed.created_at,
        ),
        later,
        later.parcel_id == failed.parcel_id,
    )
    still_needed = and_(
        failed.unsent.is_distinct_from(Unsent.NOT_NEEDED.value),
        failed.kind != Kind.PHONE_CHECK.value,
    )
    statement = select(failed.id).where(lost, still_needed, ~exists(made_up_for)).limit(1)
    return session.scalar(within(statement, failed, failed.parcel_id == parcel_id)) is not None


def has_not_heard_of_the_code(session: Session, parcel_id: UUID) -> datetime | None:
    """Since when a message with the recipient's code has been on its way, when none has arrived.
    None when one did, or when none was sent."""
    row = MessageRow
    codes = [kind.value for kind in COLLECTION_CODES]
    mine = and_(row.parcel_id == parcel_id, row.kind.in_(codes))
    withdrawn = row.status == MessageStatus.WITHDRAWN.value
    statement = select(
        func.min(row.created_at).filter(~withdrawn),
        func.count().filter(row.status == MessageStatus.DELIVERED.value),
    )
    since, arrived = session.execute(within(statement, row, mine)).one()
    return None if arrived else since


def sent_to_phone(
    session: Session,
    parcel_ids: Collection[UUID],
    person_id: UUID | None,
    corrected_at: Mapping[UUID, datetime],
    since: datetime,
    at_most: int,
) -> list[SentCard]:
    """What really went out to one phone, the newest first: as the recipient of these parcels, and
    as a person with an account."""
    row, attempt = MessageRow, MessageAttemptRow
    left = attempt.status.not_in([AttemptStatus.REFUSED.value, AttemptStatus.SENDING.value])
    to_recipient = and_(
        row.kind.in_(_RECIPIENTS),
        or_(
            *(
                and_(_about(parcel_id), _started_since(corrected_at.get(parcel_id)))
                for parcel_id in parcel_ids
            ),
            false(),
        ),
    )
    to_person = row.person_id == person_id if person_id else false()
    statement = (
        select(row.kind, attempt.started_at)
        .join(attempt, attempt.message_id == row.id)
        .where(left, attempt.started_at >= since)
        .order_by(attempt.started_at.desc(), attempt.id)
        .limit(at_most)
    )
    reach = or_(to_recipient, to_person)
    found = session.execute(within(within(statement, row, reach), attempt, true()))
    return [SentCard(kind, sent_at) for kind, sent_at in found]


@dataclass(frozen=True)
class CodeMessageCard:
    """What became of a message with the recipient's code. Never what it said. It failed as soon
    as the network says so of every try, also while another one is still to come."""

    sent_at: datetime | None
    outcome: Literal["arrived", "failed", "not_said"]


def last_code_message(session: Session, parcel_id: UUID, since: datetime) -> CodeMessageCard | None:
    row, attempt = MessageRow, MessageAttemptRow
    codes = [kind.value for kind in COLLECTION_CODES]
    mine = and_(row.parcel_id == parcel_id, row.kind.in_(codes), row.created_at >= since)
    newest = select(row.id, row.status).order_by(row.created_at.desc()).limit(1)
    found = session.execute(within(newest, row, mine)).one_or_none()
    if found is None:
        return None
    tries = select(attempt.status, attempt.started_at)
    tried = session.execute(within(tries, attempt, attempt.message_id == found.id)).all()
    never_left = (AttemptStatus.REFUSED.value, AttemptStatus.SENDING.value)
    sent = [one for one in tried if one.status not in never_left]
    failed = bool(sent) and all(one.status == AttemptStatus.FAILED.value for one in sent)
    outcome: Literal["arrived", "failed", "not_said"] = "failed" if failed else "not_said"
    if found.status == MessageStatus.DELIVERED.value:
        outcome = "arrived"
    elif found.status == MessageStatus.NOT_DELIVERED.value:
        outcome = "failed"
    return CodeMessageCard(max((one.started_at for one in sent), default=None), outcome)


def nothing_gets_out_since(session: Session) -> datetime | None:
    goes_on = MessageOutageRow.ended_at.is_(None)
    return session.scalar(select(MessageOutageRow.began_at).where(goes_on))


@dataclass(frozen=True)
class ChosenCard:
    language: str
    stopped: frozenset[str]
    saved_at: datetime | None


def chosen_for(session: Session, phone: Secret, otherwise: str) -> ChosenCard:
    """`otherwise` is the language of those who chose none."""
    row = MessagePreferenceRow
    chosen = select(row.language, row.stopped, row.updated_at)
    found = session.execute(within(chosen, row, row.phone == phone.reveal())).one_or_none()
    if found is None:
        return ChosenCard(otherwise, frozenset(), None)
    return ChosenCard(found.language, frozenset(found.stopped), found.updated_at)
