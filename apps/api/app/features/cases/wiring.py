from collections.abc import Callable
from dataclasses import dataclass
from datetime import timedelta

from app.features.cases.adapters import RulesFromSettings, SqlCases, SqlPhotos
from app.features.cases.commands.answering import Answering
from app.features.cases.commands.telling import Telling
from app.features.cases.domain.case import (
    LONGEST_WORDS,
    MOST_PHOTOS_AT_ONCE,
    CaseKind,
    CaseStatus,
    ClosedBecause,
    EntryKind,
    ProvedBy,
    Told,
    Trouble,
    is_for_the_seller,
    plain,
)
from app.features.cases.domain.picture import LARGEST_FILE
from app.features.cases.policy import CasePolicy
from app.features.cases.ports import Surroundings
from app.features.settings.queries import SqlSettingValues
from app.shared.clock import Clock
from app.shared.jobs import Job, job_context
from app.shared.uow import Transactions, UnitOfWork

__all__ = [
    "LARGEST_FILE",
    "LONGEST_WORDS",
    "MOST_PHOTOS_AT_ONCE",
    "CaseKind",
    "CasePartners",
    "CaseStatus",
    "ClosedBecause",
    "EntryKind",
    "ProvedBy",
    "Told",
    "Trouble",
    "answering",
    "case_jobs",
    "is_for_the_seller",
    "plain",
    "telling",
]

AT_ONCE = 100
UNUSED_FOR = timedelta(hours=1)
"""A photo comes a moment before the report that names it."""


@dataclass(frozen=True)
class CasePartners:
    around: Callable[[UnitOfWork], Surroundings]


def _rules(uow: UnitOfWork) -> RulesFromSettings:
    return RulesFromSettings(SqlSettingValues(uow.session))


def telling(uow: UnitOfWork, partners: CasePartners) -> Telling:
    session = uow.session
    return Telling(
        uow.context,
        SqlCases(session),
        SqlPhotos(session, uow.context.now()),
        _rules(uow),
        partners.around(uow),
        uow.audit,
    )


def answering(uow: UnitOfWork, partners: CasePartners) -> Answering:
    return Answering(
        uow.context,
        SqlCases(uow.session),
        _rules(uow),
        partners.around(uow),
        uow.audit,
        CasePolicy(),
    )


def case_jobs(partners: CasePartners) -> list[Job]:
    def move_on(transactions: Transactions, clock: Clock) -> int:
        with transactions.sessions() as session:
            silent = list(SqlCases(session).silent(clock.now(), AT_ONCE))
        moved = 0
        for case_id in silent:
            with transactions.begin(job_context(clock)) as uow:
                moved += answering(uow, partners).move_on(case_id)
        return moved

    return [Job("cases.move_on", move_on), Job("cases.forget_photos", forget_photos)]


def forget_photos(transactions: Transactions, clock: Clock) -> int:
    now = clock.now()
    with transactions.begin(job_context(clock)) as uow:
        kept = _rules(uow).at(now).photos_kept
        photos = SqlPhotos(uow.session, now)
        return photos.forget(now - kept, now - UNUSED_FOR, AT_ONCE)
