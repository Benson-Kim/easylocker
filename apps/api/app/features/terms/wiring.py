from datetime import datetime
from uuid import UUID

from sqlalchemy.orm import Session

from app.features.identity.wiring import tell_sellers_of_terms
from app.features.terms.adapters import RegisteredSellers, RulesFromSettings, SqlTerms
from app.features.terms.commands import TermsCommands
from app.features.terms.policy import TermsPolicy
from app.features.terms.queries import TermsQueries
from app.shared.uow import UnitOfWork

AT_ONCE = 200


def terms_commands(uow: UnitOfWork) -> TermsCommands:
    session = uow.session
    return TermsCommands(
        uow.context,
        SqlTerms(session),
        RegisteredSellers(session),
        RulesFromSettings(session),
        uow.audit,
        uow.outbox,
        TermsPolicy(),
    )


def terms_queries(session: Session, now: datetime) -> TermsQueries:
    return TermsQueries(session, TermsPolicy(), now)


def tell_some_sellers(uow: UnitOfWork, after: UUID | None) -> UUID | None:
    """The last one who was told. None when there was nobody left."""
    return tell_sellers_of_terms(uow, after, AT_ONCE)
