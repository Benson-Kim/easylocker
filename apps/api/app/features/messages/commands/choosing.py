from collections.abc import Collection
from dataclasses import dataclass, field
from datetime import timedelta
from uuid import UUID

from app.features.messages.domain.kinds import CAN_BE_STOPPED, Kind, Language
from app.features.messages.ports import Preference, Preferences, Recipients
from app.shared.errors import NotFound, TooManyRequests
from app.shared.limits import Limit, RateLimiter
from app.shared.network import ClientAddress
from app.shared.ports import AuditRecord, AuditTrail, Subject
from app.shared.request_context import RequestContext
from app.shared.secret import Secret

WRONG_FOR_A_PARCEL = Limit("recipient.wrong_for_a_parcel", 10, timedelta(hours=1))
WRONG_FROM_AN_ADDRESS = Limit("recipient.wrong_from_an_address", 60, timedelta(minutes=10))


@dataclass(frozen=True)
class Proof:
    """What is written on the message a recipient got, and the end of their number."""

    tracking_number: str
    phone_ends_in: str = field(repr=False)
    address: ClientAddress


class Door:
    """Lets a person without an account see what is theirs. A number that does not exist and wrong
    digits get the same answer. Only wrong tries count."""

    def __init__(self, recipients: Recipients, limiter: RateLimiter) -> None:
        self._recipients = recipients
        self._limiter = limiter

    def open(self, proof: Proof) -> tuple[UUID, Secret]:
        counted = [
            (WRONG_FOR_A_PARCEL, proof.tracking_number),
            (WRONG_FROM_AN_ADDRESS, proof.address.neighbourhood),
        ]
        for limit, who in counted:
            wait = self._limiter.wait_left(limit, who)
            if wait is not None:
                raise TooManyRequests(wait)
        found = self._recipients.proven(proof.tracking_number, proof.phone_ends_in)
        if found is None:
            for limit, who in counted:
                self._limiter.wait_for(limit, who)
            raise NotFound("We could not match these. Check the SMS.", code="no_match")
        return found


class Choosing:
    def __init__(
        self, context: RequestContext, door: Door, preferences: Preferences, audit: AuditTrail
    ) -> None:
        self._context = context
        self._door = door
        self._preferences = preferences
        self._audit = audit

    def choose(self, proof: Proof, language: Language, stopped: Collection[Kind]) -> Preference:
        """For every later message to this number. What a person needs to get the parcel cannot be
        stopped."""
        parcel_id, phone = self._door.open(proof)
        chosen = Preference(language, frozenset(stopped) & CAN_BE_STOPPED)
        self._preferences.save(phone, chosen, self._context.now())
        self._audit.record(
            AuditRecord(
                "message_preference.chosen",
                Subject("parcel", parcel_id),
                {
                    "language": language.value,
                    "stopped": sorted(kind.value for kind in chosen.stopped),
                },
            )
        )
        return chosen
