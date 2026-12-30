"""Stand-ins for grants, printed manifests and compartments. Every value lives in memory, is lost
on restart and does not roll back. `app/partners.py` uses them in local and test environments."""

from dataclasses import dataclass, field, replace
from datetime import datetime
from uuid import UUID

from easylocker_rules import Grant


@dataclass
class FakeGrants:
    """Grants are put here with `issue`. A code that was not issued is refused."""

    known: dict[str, Grant] = field(default_factory=dict)
    replacements: dict[str, str] = field(default_factory=dict)
    sent_to: dict[str, set[str]] = field(default_factory=dict)
    wrong_codes: list[tuple[UUID, UUID, int]] = field(default_factory=list)

    def issue(self, grant: Grant, *devices: UUID, replaces: str | None = None) -> None:
        self.known[grant.id] = grant
        self.sent_to[grant.id] = {str(device) for device in devices}
        if replaces:
            self.replacements[replaces] = grant.id

    def for_event(self, grant_id: UUID, device_id: UUID, handover_id: UUID) -> Grant | None:
        return self.known.get(str(grant_id))

    def consume(
        self, grant_id: UUID, device_id: UUID, handover_id: UUID, effective_at: datetime
    ) -> None:
        grant = self.known[str(grant_id)]
        if not grant.consumed:
            self.known[grant.id] = replace(
                grant, consumed=True, consumed_handover_id=str(handover_id)
            )
        if grant.id in self.replacements:
            self.revoke(self.replacements[grant.id])

    def revoke(self, grant_id: str) -> None:
        self.known[grant_id] = replace(self.known[grant_id], revoked=True)

    def revoke_all_on(self, device_id: UUID) -> int:
        live = [
            grant_id
            for grant_id, devices in self.sent_to.items()
            if str(device_id) in devices and not self.known[grant_id].revoked
        ]
        for grant_id in live:
            self.revoke(grant_id)
        return len(live)

    def reject(
        self, grant_id: UUID, device_id: UUID, sequence: int, location_id: UUID | None
    ) -> bool:
        self.wrong_codes.append((grant_id, device_id, sequence))
        return True


@dataclass
class FakePaperCodes:
    printed: set[tuple[str, str, str]] = field(default_factory=set)

    def is_printed(self, code: str, handover_id: UUID, parcel_id: UUID) -> bool:
        return (code, str(handover_id), str(parcel_id)) in self.printed


@dataclass
class FakeCompartments:
    """`sites` names the locker each compartment is in."""

    sites: dict[str, str] = field(default_factory=dict)

    def of_controller(self, location_id: UUID) -> frozenset[str]:
        return frozenset(
            compartment for compartment, site in self.sites.items() if site == str(location_id)
        )

    def location_of(self, compartment_id: str) -> str | None:
        return self.sites.get(compartment_id)

    def is_reserved_for(self, compartment_id: str, parcel_id: str) -> bool:
        return compartment_id in self.sites


@dataclass(frozen=True)
class FakeCustodyPartners:
    grants: FakeGrants = field(default_factory=FakeGrants)
    papers: FakePaperCodes = field(default_factory=FakePaperCodes)
    compartments: FakeCompartments = field(default_factory=FakeCompartments)
