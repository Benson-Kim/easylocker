from collections.abc import Sequence
from datetime import date, datetime
from uuid import UUID, uuid4

from sqlalchemy import func, select, tuple_
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.features.payments.domain.portal import PortalLine, PortalStatement
from app.features.payments.tables import PortalLineRow, PortalStatementRow

AT_ONCE = 1000
KES = "KES"


class SqlPortalStatements:
    def __init__(self, session: Session, now: datetime) -> None:
        self._session = session
        self._now = now

    def hold(self, provider: str) -> None:
        self._session.execute(
            select(func.pg_advisory_xact_lock(func.hashtext(f"portal_statement:{provider}")))
        )

    def with_digest(self, provider: str, digest: str) -> UUID | None:
        row = PortalStatementRow
        wanted = select(row.id).where(row.provider == provider, row.sha256 == digest)
        return self._session.scalars(wanted).one_or_none()

    def contradicts(self, provider: str, lines: Sequence[PortalLine]) -> bool:
        row = PortalLineRow
        for start in range(0, len(lines), AT_ONCE):
            some = {line.key: line for line in lines[start : start + AT_ONCE]}
            keys = [(receipt, is_out, kind.value) for receipt, is_out, kind in some]
            known = self._session.execute(
                select(row.receipt, row.is_out, row.kind, row.amount, row.at).where(
                    row.provider == provider,
                    tuple_(row.receipt, row.is_out, row.kind).in_(keys),
                )
            )
            by_key = {(key[0], key[1], key[2].value): line for key, line in some.items()}
            for receipt, is_out, kind, amount, at in known:
                line = by_key[(receipt, is_out, kind)]
                if (line.amount, line.at) != (amount, at):
                    return True
        return False

    def add(
        self,
        statement_id: UUID,
        provider: str,
        first: date,
        digest: str,
        statement: PortalStatement,
        by: UUID | None,
    ) -> None:
        self._session.execute(
            insert(PortalStatementRow).values(
                id=statement_id,
                provider=provider,
                month=first,
                sha256=digest,
                lines=len(statement.lines),
                repeated=statement.repeated,
                not_completed=statement.not_completed,
                is_unbroken=statement.is_unbroken,
                begins_at=statement.begins_at,
                ends_at=statement.ends_at,
                read_by_id=by,
                created_at=self._now,
            )
        )
        for start in range(0, len(statement.lines), AT_ONCE):
            self._session.execute(
                insert(PortalLineRow).on_conflict_do_nothing(),
                [
                    {
                        "id": uuid4(),
                        "portal_statement_id": statement_id,
                        "provider": provider,
                        "receipt": line.receipt,
                        "at": line.at,
                        "amount": line.amount,
                        "currency": KES,
                        "is_out": line.is_out,
                        "kind": line.kind.value,
                        "about_receipt": line.about,
                        "created_at": self._now,
                    }
                    for line in statement.lines[start : start + AT_ONCE]
                ],
            )
