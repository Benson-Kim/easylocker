from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from sqlalchemy.orm import Session

from app.features.number_changes.adapters import SqlNumberChanges
from app.features.number_changes.commands.changing import ChangingNumbers, Tools
from app.features.number_changes.commands.refusals import change_not_found
from app.features.number_changes.policy import NumberChangePolicy
from app.features.number_changes.ports import (
    Codes,
    EarlierPhone,
    Parcels,
    People,
    TwoPeople,
    Waits,
)
from app.features.number_changes.queries import (
    BothNumbers,
    NumberChangeQueries,
    changes_to_look_at,
)
from app.shared.clock import Clock
from app.shared.jobs import Job, job_context
from app.shared.ports import AuditRecord, Subject
from app.shared.standing import NamesOf, nobody_named
from app.shared.uow import Transactions, UnitOfWork

AT_ONCE = 100


@dataclass(frozen=True)
class NumberChangePartners:
    """What other features supply, each for the transaction it joins."""

    parcels: Callable[[UnitOfWork], Parcels]
    people: Callable[[UnitOfWork], People]
    two_people: Callable[[UnitOfWork], TwoPeople]
    codes: Callable[[UnitOfWork], Codes]
    earlier: Callable[[Session], EarlierPhone]
    waits: Callable[[Session], Waits]


def changing(uow: UnitOfWork, partners: NumberChangePartners) -> ChangingNumbers:
    return ChangingNumbers(
        uow.context,
        Tools(
            SqlNumberChanges(uow.session),
            partners.parcels(uow),
            partners.people(uow),
            partners.two_people(uow),
            partners.codes(uow),
            partners.earlier(uow.session),
            partners.waits(uow.session),
            uow.outbox,
            uow.audit,
            NumberChangePolicy(),
        ),
    )


def number_change_queries(
    session: Session, names_of: NamesOf, now: datetime
) -> NumberChangeQueries:
    return NumberChangeQueries(session, NumberChangePolicy(), names_of, now)


def show_both_numbers(uow: UnitOfWork, parcel_id: UUID, change_id: UUID) -> BothNumbers:
    """For somebody who wants to call. The record of who saw them commits before they are sent."""
    queries = number_change_queries(uow.session, nobody_named, uow.context.now())
    found = queries.numbers(uow.context.actor, change_id)
    if found.parcel_id != parcel_id:
        raise change_not_found()
    subject = Subject("recipient_phone_change", change_id)
    uow.audit.record(AuditRecord("recipient_phone.numbers_shown", subject, {}))
    return found


def number_change_jobs(partners: NumberChangePartners) -> list[Job]:
    def go_on(transactions: Transactions, clock: Clock) -> int:
        """One transaction for each, so that one of them cannot undo the others."""
        with transactions.sessions() as session:
            found: list[UUID] = []
            while page := changes_to_look_at(session, found[-1] if found else None, AT_ONCE):
                found += page
        moved = 0
        for change_id in found:
            with transactions.begin(job_context(clock)) as uow:
                moved += changing(uow, partners).go_on(change_id)
        return moved

    return [Job("number_changes.go_on", go_on)]
