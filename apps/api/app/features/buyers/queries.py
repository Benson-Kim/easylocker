from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass, field, replace
from datetime import datetime
from uuid import UUID

from sqlalchemy import and_, select
from sqlalchemy.orm import Session

from app.features.buyers.domain.code_state import CodeState, UsedUp, state_of
from app.features.buyers.domain.collector import Collector
from app.features.buyers.domain.story import (
    Missed,
    Refusal,
    Step,
    missed_visit,
    refusal_of,
    refused_early_at,
    steps_of,
)
from app.features.buyers.domain.waiting import Wait, said_since, wait_of
from app.features.buyers.ports import (
    Preferences,
    SeenParcel,
    SentMessage,
    WhatBuyersSee,
    WhatTheySaid,
)
from app.features.buyers.tables import BuyerParcelRow
from app.shared.tenancy import within


@dataclass(frozen=True)
class ParcelPage:
    """`names_withheld` when the seller asked for it: then neither they nor the goods are named."""

    parcel: SeenParcel
    names_withheld: bool
    wait: Wait | None
    accepted_at: datetime | None
    missed: Missed | None
    refusal: Refusal | None
    refused_early_at: datetime | None
    object_until: datetime | None
    steps: list[Step]


@dataclass(frozen=True)
class CollectorPage:
    name: str | None = field(repr=False)
    since: datetime | None
    removed_at: datetime | None
    code_was_replaced: bool
    can_be_named: bool


class BuyerQueries:
    def __init__(self, seen: WhatBuyersSee, said: WhatTheySaid, now: datetime) -> None:
        self._seen = seen
        self._said = said
        self._now = now

    def parcel(self, parcel_id: UUID, *, holds_the_phone: bool = False) -> ParcelPage:
        parcel, said = self._seen.parcel(parcel_id), self._said.of(parcel_id)
        names_withheld = parcel.is_discreet and not holds_the_phone
        if names_withheld:
            parcel = replace(parcel, seller=None, contents=None, sealed_goods=None)
        is_theirs = said_since(said.accepted_at, self._seen.phone_corrected_at(parcel_id))
        return ParcelPage(
            parcel=parcel,
            names_withheld=names_withheld,
            wait=wait_of(
                parcel.deadline,
                parcel.time_stands_still_since,
                parcel.place.out_since if parcel.place else None,
            ),
            accepted_at=said.accepted_at if is_theirs else None,
            missed=None if parcel.goes_back else missed_visit(parcel.status, parcel.news),
            refusal=None
            if parcel.goes_back
            else refusal_of(parcel.status, parcel.refusal_reason, parcel.news, said.refused_at),
            refused_early_at=refused_early_at(parcel.news),
            object_until=None
            if parcel.goes_back or parcel.refusal_in_doubt
            else parcel.object_until,
            steps=steps_of(parcel.news),
        )

    def collector(self, parcel_id: UUID) -> CollectorPage:
        """The name is the earlier one's business once the phone was corrected."""
        said, corrected_at = self._said.of(parcel_id), self._seen.phone_corrected_at(parcel_id)
        is_theirs = said_since(said.collector_at, corrected_at)
        can_be_named = self._seen.can_be_collected(parcel_id)
        gone_at = said.collector_gone_at if is_theirs else None
        named = said.collector_name is not None and is_theirs and can_be_named
        return CollectorPage(
            name=said.collector_name if named else None,
            since=said.collector_at if named else None,
            removed_at=gone_at,
            code_was_replaced=gone_at is not None and said.code_was_replaced,
            can_be_named=can_be_named,
        )

    def sent(self, parcel_id: UUID) -> Sequence[SentMessage]:
        return self._seen.sent(parcel_id)

    def preferences(self, parcel_id: UUID) -> Preferences:
        return self._seen.preferences(parcel_id)

    def code(self, parcel_id: UUID, used_up: UsedUp | None) -> CodeState:
        """Whoever asks learns what became of the message, and never the code."""
        asked_at = self._said.of(parcel_id).code_asked_at
        return state_of(
            self._seen.code(parcel_id),
            asked_at,
            self._seen.last_code_message(parcel_id, asked_at) if asked_at else None,
            used_up,
            self._seen.no_message_leaves_since(),
            self._now,
        )


def named_collectors(
    session: Session, parcel_ids: Collection[UUID], phones_corrected: Mapping[UUID, datetime]
) -> dict[UUID, Collector]:
    """Whom the recipients of these parcels let collect. A name from before the phone was corrected
    was somebody else's wish. The caller leaves out what nobody collects any more."""
    row = BuyerParcelRow
    named = within(
        select(row.parcel_id, row.collector_name, row.collector_at),
        row,
        and_(row.parcel_id.in_(parcel_ids), row.collector_name.is_not(None)),
    )
    return {
        parcel_id: Collector(name, since)
        for parcel_id, name, since in session.execute(named)
        if said_since(since, phones_corrected.get(parcel_id))
    }
