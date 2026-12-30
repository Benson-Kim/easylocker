from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Literal
from uuid import UUID

from sqlalchemy import and_, select, true
from sqlalchemy.orm import Session

from app.features.terms.domain.terms import Language, TermsStatus, digest_of
from app.features.terms.policy import TermsPolicy
from app.features.terms.tables import TermsAcceptanceRow, TermsRow, terms_coming, terms_in_force
from app.shared.errors import NotFound
from app.shared.pagination import PageRequest, fetch_page
from app.shared.request_context import Actor
from app.shared.scope import Scope
from app.shared.standing import NamesOf
from app.shared.tenancy import within

Standing = Literal["agreed", "not_agreed", "missing"]


@dataclass(frozen=True)
class TermsShown:
    id: UUID
    number: int
    starts_at: datetime
    language: Language
    text: str
    what_changed: str
    digest: str


@dataclass(frozen=True)
class TermsCard:
    row: TermsRow
    names: Mapping[UUID, str]

    def name_of(self, person_id: UUID | None) -> str | None:
        return self.names.get(person_id) if person_id else None


@dataclass(frozen=True)
class AcceptanceCard:
    row: TermsAcceptanceRow
    number: int


@dataclass(frozen=True)
class SellersStanding:
    in_force: UUID | None
    agreed: bool
    coming: UUID | None
    starts_at: datetime | None
    agreed_to_coming: bool


def in_force(session: Session, now: datetime) -> TermsRow | None:
    return session.scalars(terms_in_force(now)).one_or_none()


def coming(session: Session, now: datetime) -> TermsRow | None:
    return session.scalars(terms_coming(now)).one_or_none()


def standing_of(session: Session, seller_id: UUID, now: datetime) -> Standing:
    """missing: no terms are in force, so nobody can have agreed to any."""
    terms = in_force(session, now)
    if terms is None:
        return "missing"
    return "agreed" if terms.id in _agreed(session, seller_id, [terms.id]) else "not_agreed"


def terms_at(session: Session, moment: datetime) -> UUID | None:
    """What applied to a parcel booked then. A later text changes nothing about it."""
    found = in_force(session, moment)
    return found.id if found else None


def _agreed(session: Session, seller_id: UUID, terms: Collection[UUID]) -> set[UUID]:
    row = TermsAcceptanceRow
    statement = select(row.terms_id).where(row.terms_id.in_(terms))
    return set(session.scalars(within(statement, row, Scope.organisation(seller_id))))


class TermsQueries:
    def __init__(self, session: Session, policy: TermsPolicy, now: datetime) -> None:
        self._session = session
        self._policy = policy
        self._now = now

    def shown(self, language: Language, *, next_ones: bool) -> TermsShown:
        """For everybody, also before they register."""
        find = coming if next_ones else in_force
        row = find(self._session, self._now)
        if row is None:
            raise NotFound("There are no such terms now.", code="terms_missing")
        return _shown(row, language)

    def published(self, terms_id: UUID, language: Language) -> TermsShown:
        """Also those that others replaced, so that a seller can read what they agreed to."""
        is_it = and_(TermsRow.id == terms_id, TermsRow.status == TermsStatus.PUBLISHED.value)
        row = self._session.scalars(within(select(TermsRow), TermsRow, is_it)).one_or_none()
        if row is None:
            raise NotFound("These terms were not found.")
        return _shown(row, language)

    def standing(self, actor: Actor) -> SellersStanding:
        seller_id = actor.organisation_id
        if seller_id is None:
            raise NotFound("Choose the seller you are working for first.")
        now_in_force = in_force(self._session, self._now)
        next_ones = coming(self._session, self._now)
        ids = [one.id for one in (now_in_force, next_ones) if one]
        agreed = _agreed(self._session, seller_id, ids)
        return SellersStanding(
            in_force=now_in_force.id if now_in_force else None,
            agreed=now_in_force is not None and now_in_force.id in agreed,
            coming=next_ones.id if next_ones else None,
            starts_at=next_ones.starts_at if next_ones else None,
            agreed_to_coming=next_ones is not None and next_ones.id in agreed,
        )

    def one(self, actor: Actor, terms_id: UUID, names_of: NamesOf) -> TermsCard:
        self._policy.read_all(actor)
        one = TermsRow.id == terms_id
        found = within(select(TermsRow), TermsRow, one).execution_options(populate_existing=True)
        row = self._session.scalars(found).one_or_none()
        if row is None:
            raise NotFound("These terms were not found.")
        return self._cards([row], names_of)[0]

    def page(
        self, actor: Actor, request: PageRequest, names_of: NamesOf
    ) -> tuple[Sequence[TermsCard], str | None]:
        self._policy.read_all(actor)
        page = fetch_page(
            self._session,
            within(select(TermsRow), TermsRow, true()),
            request,
            created_at=TermsRow.created_at,
            row_id=TermsRow.id,
        )
        return self._cards(page.items, names_of), page.next_cursor

    def acceptances(
        self, actor: Actor, seller_id: UUID | None, request: PageRequest
    ) -> tuple[Sequence[AcceptanceCard], str | None]:
        row = TermsAcceptanceRow
        statement = within(select(row), row, self._policy.read_acceptances(actor))
        if seller_id is not None:
            statement = statement.where(row.organisation_id == seller_id)
        page = fetch_page(
            self._session, statement, request, created_at=row.created_at, row_id=row.id
        )
        about = TermsRow.id.in_([item.terms_id for item in page.items])
        numbered = select(TermsRow.id, TermsRow.number)
        found = self._session.execute(within(numbered, TermsRow, about)).all()
        numbers = {terms_id: number for terms_id, number in found}
        return [
            AcceptanceCard(item, numbers[item.terms_id]) for item in page.items
        ], page.next_cursor

    def _cards(self, rows: Sequence[TermsRow], names_of: NamesOf) -> list[TermsCard]:
        people = [one for row in rows for one in (row.written_by, row.published_by) if one]
        names = names_of(self._session, people)
        return [TermsCard(row, names) for row in rows]


def _shown(row: TermsRow, language: Language) -> TermsShown:
    if row.number is None or row.starts_at is None:
        raise AssertionError("published terms have a number and a start")
    text = row.text_en if language is Language.ENGLISH else row.text_sw
    return TermsShown(
        row.id, row.number, row.starts_at, language, text, row.what_changed, digest_of(text)
    )
