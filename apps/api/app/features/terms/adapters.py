from datetime import datetime, timedelta
from typing import Any
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.features.identity.queries import seller_standing
from app.features.settings.queries import (
    STAFF_FRESH_MINUTES,
    TERMS_NOTICE_DAYS,
    SqlSettingValues,
)
from app.features.terms.domain.terms import Acceptance, Terms, TermsStatus, TermsText
from app.features.terms.tables import (
    TermsAcceptanceRow,
    TermsRow,
    terms_coming,
    terms_in_force,
)
from app.shared.errors import Conflict
from app.shared.tenancy import within
from app.shared.versioning import update_versioned


class SqlTerms:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, terms: Terms) -> None:
        row = TermsRow(
            id=terms.id,
            text_en=terms.text.english,
            text_sw=terms.text.swahili,
            what_changed=terms.text.what_changed,
            approved_reference=terms.approved_reference,
            wanted_start=terms.wanted_start,
            written_by=terms.written_by,
            version=terms.version,
            created_at=terms.created_at,
            **_changing_columns(terms),
        )
        try:
            with self._session.begin_nested():
                self._session.add(row)
        except IntegrityError:
            raise Conflict(
                "Another text waits to be published. Publish or withdraw it first.",
                code="draft_exists",
            ) from None

    def find_locked(self, terms_id: UUID) -> Terms | None:
        one = TermsRow.id == terms_id
        statement = within(select(TermsRow), TermsRow, one).with_for_update()
        row = self._session.scalars(
            statement.execution_options(populate_existing=True)
        ).one_or_none()
        return _to_terms(row) if row else None

    def save(self, terms: Terms, expected_version: int) -> None:
        update_versioned(
            self._session,
            TermsRow,
            terms.id,
            expected_version=expected_version,
            new_version=terms.version,
            values=_changing_columns(terms),
            reach=TermsRow.id == terms.id,
        )

    def next_number(self) -> int:
        self._session.execute(select(func.pg_advisory_xact_lock(func.hashtext("terms"))))
        numbered = TermsRow.number.is_not(None)
        last = self._session.scalar(within(select(func.max(TermsRow.number)), TermsRow, numbered))
        return (last or 0) + 1

    def coming(self, now: datetime) -> bool:
        return self._session.scalars(terms_coming(now)).one_or_none() is not None

    def in_force(self, now: datetime) -> UUID | None:
        found = self._session.scalars(terms_in_force(now)).one_or_none()
        return found.id if found else None

    def accept(self, acceptance: Acceptance) -> bool:
        row = TermsAcceptanceRow(
            id=acceptance.id,
            terms_id=acceptance.terms_id,
            organisation_id=acceptance.organisation_id,
            accepted_by=acceptance.accepted_by,
            language=acceptance.language.value,
            digest=acceptance.digest,
            created_at=acceptance.accepted_at,
        )
        try:
            with self._session.begin_nested():
                self._session.add(row)
        except IntegrityError:
            return False
        return True


class RegisteredSellers:
    def __init__(self, session: Session) -> None:
        self._session = session

    def is_seller(self, organisation_id: UUID) -> bool:
        return seller_standing(self._session, organisation_id) is not None


class RulesFromSettings:
    def __init__(self, session: Session) -> None:
        self._values = SqlSettingValues(session)

    def notice(self, now: datetime) -> timedelta:
        return timedelta(days=self._values.value(TERMS_NOTICE_DAYS, now))

    def fresh_for(self, now: datetime) -> timedelta:
        return timedelta(minutes=self._values.value(STAFF_FRESH_MINUTES, now))


def _changing_columns(terms: Terms) -> dict[str, Any]:
    return {
        "status": terms.status.value,
        "number": terms.number,
        "starts_at": terms.starts_at,
        "published_by": terms.published_by,
        "published_at": terms.published_at,
        "withdrawn_by": terms.withdrawn_by,
        "withdrawn_at": terms.withdrawn_at,
        "updated_at": terms.updated_at,
    }


def _to_terms(row: TermsRow) -> Terms:
    return Terms(
        id=row.id,
        text=TermsText(row.text_en, row.text_sw, row.what_changed),
        approved_reference=row.approved_reference,
        wanted_start=row.wanted_start,
        written_by=row.written_by,
        status=TermsStatus(row.status),
        version=row.version,
        created_at=row.created_at,
        updated_at=row.updated_at,
        number=row.number,
        starts_at=row.starts_at,
        published_by=row.published_by,
        published_at=row.published_at,
        withdrawn_by=row.withdrawn_by,
        withdrawn_at=row.withdrawn_at,
    )
