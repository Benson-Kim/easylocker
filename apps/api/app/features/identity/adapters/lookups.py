from datetime import timedelta

from sqlalchemy import and_, cast, literal, or_, select
from sqlalchemy.dialects.postgresql import INET

from app.features.identity.tables import SessionRow, UserRow
from app.shared.clock import Clock
from app.shared.network import UNKNOWN
from app.shared.tenancy import within
from app.shared.uow import Transactions

REMEMBERED_FOR = timedelta(days=90)


class SqlSignInLookups:
    """Each read takes a connection for itself and gives it back, so none is held during the slow
    password hash."""

    def __init__(self, transactions: Transactions, clock: Clock) -> None:
        self._transactions = transactions
        self._clock = clock

    def password_hash(self, email: str) -> str | None:
        with self._transactions.sessions() as database:
            found: str | None = database.scalar(
                within(select(UserRow.password_hash), UserRow, UserRow.email == email)
            )
        return found

    def signed_in_before(self, contact: str, neighbourhood: str) -> bool:
        if neighbourhood == UNKNOWN:
            return False
        here = cast(literal(neighbourhood), INET)
        theirs = and_(
            SessionRow.user_id == UserRow.id,
            or_(UserRow.email == contact, UserRow.phone == contact),
        )
        statement = (
            select(SessionRow.id)
            .join(UserRow, UserRow.id == SessionRow.user_id)
            .where(
                SessionRow.created_ip.op("<<=")(here),
                SessionRow.created_at > self._clock.now() - REMEMBERED_FOR,
            )
            .limit(1)
        )
        with self._transactions.sessions() as database:
            scoped = within(within(statement, SessionRow, theirs), UserRow, theirs)
            return database.scalar(scoped) is not None
