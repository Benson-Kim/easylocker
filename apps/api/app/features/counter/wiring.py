from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy.orm import Session

from app.features.counter.adapters import SqlReports, SqlShelves
from app.features.counter.commands import CounterCommands, CounterTools
from app.features.counter.policy import CounterPolicy
from app.features.counter.ports import Cases, ParcelsAtShops, Shops
from app.features.counter.queries import CounterQueries, ListedParcels, ReportQueries, Searches
from app.shared.uow import UnitOfWork


@dataclass(frozen=True)
class CounterPeers:
    """What other features supply. The first three only read."""

    shops: Callable[[Session], Shops]
    listed: Callable[[Session, datetime], ListedParcels]
    searches: Callable[[Session], Searches]
    parcels: Callable[[UnitOfWork], ParcelsAtShops]
    cases: Callable[[UnitOfWork], Cases]


def counter_commands(uow: UnitOfWork, peers: CounterPeers) -> CounterCommands:
    session = uow.session
    tools = CounterTools(
        shops=peers.shops(session),
        parcels=peers.parcels(uow),
        shelves=SqlShelves(session),
        reports=SqlReports(session),
        cases=peers.cases(uow),
        audit=uow.audit,
    )
    return CounterCommands(uow.context, tools, CounterPolicy())


def counter_queries(session: Session, peers: CounterPeers, now: datetime) -> CounterQueries:
    return CounterQueries(
        CounterPolicy(),
        peers.shops(session),
        peers.listed(session, now),
        SqlShelves(session),
        peers.searches(session),
    )


def report_queries(session: Session) -> ReportQueries:
    return ReportQueries(session, CounterPolicy())
