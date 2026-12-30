from collections.abc import Collection
from dataclasses import dataclass
from uuid import UUID, uuid4

from app.features.access_grants.commands.issuing import Issuing
from app.features.access_grants.commands.refusals import require_no_hold
from app.features.access_grants.domain.grant import DeliveryMode, GrantPurpose, GrantScope
from app.features.access_grants.domain.holder import CodeHolder, HolderKind
from app.features.access_grants.ports import CodeGenerator, Colleague, Parcels
from app.shared.errors import Conflict, NotFound
from app.shared.scope import Scope
from easylocker_rules import Holder

EVERY_PARCEL = Scope.all_organisations()


@dataclass(frozen=True)
class OneCode:
    code: str

    def new_code(self) -> str:
        return self.code


class HandingOn:
    """A rider gives parcels to a colleague. The colleague is sent one code for all of them, with
    how many they are, counts them and says the code. So nobody can pass on a parcel, or the blame
    for one, to somebody who did not agree to exactly these."""

    def __init__(self, parcels: Parcels, issuing: Issuing, codes: CodeGenerator) -> None:
        self._parcels = parcels
        self._issuing = issuing
        self._codes = codes

    def ask(self, giver: Holder, colleague: Colleague, parcel_ids: Collection[UUID]) -> UUID:
        """The id of what the colleague is asked to agree to. Asking again, for these or others,
        ends the code from before."""
        if str(colleague.rider_id) == giver.id:
            raise Conflict("You have these parcels already.", code="own_parcels")
        bundle, once = uuid4(), OneCode(self._codes.new_code())
        for parcel_id in sorted(set(parcel_ids)):
            parcel = self._parcels.lock(EVERY_PARCEL, parcel_id)
            if parcel is None or parcel.has_ended or parcel.held_by != giver:
                raise NotFound("You do not have one of these parcels, by the record.")
            require_no_hold(parcel)
            if not parcel.open_legs:
                raise Conflict("One of these parcels has nowhere to go now.", code="no_open_leg")
            scope = GrantScope(
                parcel_id,
                GrantPurpose.TRANSFER,
                DeliveryMode.OFFLINE,
                parcel.open_legs[0].id,
                colleague.rider_id,
            )
            holder = CodeHolder(HolderKind.RIDER, colleague.rider_id)
            self._issuing.hand_on(scope, holder, once, bundle)
        self._issuing.tell_bundle(bundle)
        return bundle
