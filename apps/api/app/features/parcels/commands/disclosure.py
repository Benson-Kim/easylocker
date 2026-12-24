from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from typing import Literal
from uuid import UUID

from app.shared.ports import AuditRecord, AuditTrail, Subject
from app.shared.request_context import RequestContext

Records = Literal["parcels", "saved_recipients"]


@dataclass(frozen=True)
class Shown:
    record_id: UUID
    owner_id: UUID


class DisclosureLog:
    """Writes down when someone reads personal data that belongs to another organisation: who,
    whose, and which records. Never what the records say, and never what was searched for."""

    def __init__(self, context: RequestContext, audit: AuditTrail) -> None:
        self._context = context
        self._audit = audit

    def opened(self, records: Records, shown: Shown) -> None:
        self._write(records, [shown], {"view": "detail"})

    def listed(self, records: Records, shown: Iterable[Shown], search_by: str | None) -> None:
        self._write(records, shown, {"view": "list", "search_by": search_by})

    def _write(self, records: Records, shown: Iterable[Shown], how: dict[str, str | None]) -> None:
        by_owner: dict[UUID, list[str]] = defaultdict(list)
        for item in shown:
            if item.owner_id != self._context.actor.organisation_id:
                by_owner[item.owner_id].append(str(item.record_id))
        for owner_id, ids in by_owner.items():
            self._audit.record(
                AuditRecord(
                    f"{records}.disclosed",
                    Subject("organisation", owner_id),
                    {**how, "records": ids},
                )
            )
