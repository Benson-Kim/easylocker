from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy.orm import Session

from app.features.settings.queries import SqlSettingValues
from app.features.visits.adapters import SqlVisits, TermsFromSettings
from app.features.visits.commands import Deciding, Recording, StopPay
from app.features.visits.policy import VisitPolicy
from app.features.visits.ports import Doors, Parcels
from app.features.visits.queries import VisitQueries
from app.shared.request_context import Actor
from app.shared.uow import UnitOfWork
from easylocker_rules import VisitTerms


@dataclass(frozen=True)
class VisitPartners:
    parcels: Callable[[UnitOfWork], Parcels]
    doors: Callable[[UnitOfWork], Doors]


def recording(uow: UnitOfWork, doors: Doors) -> Recording:
    visits, terms = SqlVisits(uow.session), TermsFromSettings(SqlSettingValues(uow.session))
    return Recording(uow.context, visits, terms, StopPay(visits, terms, doors))


def deciding(uow: UnitOfWork, partners: VisitPartners) -> Deciding:
    visits, terms = SqlVisits(uow.session), TermsFromSettings(SqlSettingValues(uow.session))
    return Deciding(
        uow.context,
        visits,
        StopPay(visits, terms, partners.doors(uow)),
        partners.parcels(uow),
        uow.audit,
        VisitPolicy(),
    )


def visit_queries(session: Session) -> VisitQueries:
    return VisitQueries(session, VisitPolicy())


def visit_terms(session: Session, actor: Actor, now: datetime) -> VisitTerms:
    VisitPolicy().read_terms(actor)
    return TermsFromSettings(SqlSettingValues(session)).at(now)
