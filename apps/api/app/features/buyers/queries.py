from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from app.features.buyers.domain.code_state import CodeState, UsedUp, state_of
from app.features.buyers.domain.story import Missed, Step, missed_visit, refused_at, steps_of
from app.features.buyers.domain.waiting import Wait, said_since, wait_of
from app.features.buyers.ports import SeenParcel, WhatBuyersSee, WhatTheySaid


@dataclass(frozen=True)
class ParcelPage:
    parcel: SeenParcel
    wait: Wait | None
    accepted_at: datetime | None
    missed: Missed | None
    refused_at: datetime | None
    object_until: datetime | None
    steps: list[Step]


class BuyerQueries:
    def __init__(self, seen: WhatBuyersSee, said: WhatTheySaid, now: datetime) -> None:
        self._seen = seen
        self._said = said
        self._now = now

    def parcel(self, parcel_id: UUID) -> ParcelPage:
        parcel, said = self._seen.parcel(parcel_id), self._said.of(parcel_id)
        is_theirs = said_since(said.accepted_at, self._seen.phone_corrected_at(parcel_id))
        return ParcelPage(
            parcel=parcel,
            wait=wait_of(
                parcel.deadline,
                parcel.time_stands_still_since,
                parcel.place.out_since if parcel.place else None,
            ),
            accepted_at=said.accepted_at if is_theirs else None,
            missed=None if parcel.goes_back else missed_visit(parcel.status, parcel.news),
            refused_at=None
            if parcel.goes_back
            else refused_at(parcel.status, parcel.refusal_reason, parcel.news),
            object_until=None
            if parcel.goes_back or parcel.refusal_in_doubt
            else parcel.object_until,
            steps=steps_of(parcel.news),
        )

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
