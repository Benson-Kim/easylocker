from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from types import MappingProxyType
from typing import Any
from uuid import UUID

from app.features.identity.domain.contact import COUNTRIES, email_address, phone_number
from app.features.identity.domain.roles import OrganisationKind
from app.shared.errors import Conflict, Forbidden, StaleVersion, ValidationFailed

EDITABLE = frozenset({"name", "phone", "email", "address", "tax_id"})


class LegalType(str, Enum):
    INDIVIDUAL = "individual"
    BUSINESS = "business"


class OrganisationStatus(str, Enum):
    PENDING = "pending"
    ACTIVE = "active"
    SUSPENDED = "suspended"
    CLOSED = "closed"


class Decision(str, Enum):
    APPROVED = "approved"
    REJECTED = "rejected"
    SUSPENDED = "suspended"
    REINSTATED = "reinstated"


MOVES = MappingProxyType(
    {
        Decision.APPROVED: (OrganisationStatus.PENDING, OrganisationStatus.ACTIVE),
        Decision.REJECTED: (OrganisationStatus.PENDING, OrganisationStatus.CLOSED),
        Decision.SUSPENDED: (OrganisationStatus.ACTIVE, OrganisationStatus.SUSPENDED),
        Decision.REINSTATED: (OrganisationStatus.SUSPENDED, OrganisationStatus.ACTIVE),
    }
)
"""The status each decision needs, and the one it leads to."""

UNCHECKED, CHECKED = 0, 1


@dataclass(frozen=True)
class SealedTaxId:
    """A tax id as it is stored: encrypted, with a keyed index that finds duplicates."""

    ciphertext: bytes = field(repr=False)
    blind_index: bytes = field(repr=False)


@dataclass
class Organisation:
    id: UUID
    kind: OrganisationKind
    code: str
    legal_type: LegalType
    name: str
    tax_id: SealedTaxId | None
    country: str
    phone: str
    email: str | None
    address: str | None
    status: OrganisationStatus
    kyc_level: int
    limits: Mapping[str, Any]
    version: int
    created_at: datetime
    updated_at: datetime
    registered_by: UUID | None = None

    @classmethod
    def register(
        cls,
        organisation_id: UUID,
        kind: OrganisationKind,
        code: str,
        legal_type: LegalType,
        name: str,
        country: str,
        phone: str,
        now: datetime,
        *,
        email: str | None = None,
        address: str | None = None,
        tax_id: SealedTaxId | None = None,
        registered_by: UUID | None = None,
    ) -> "Organisation":
        """Starts pending, unverified and without limits of its own, whoever registers it."""
        if country not in COUNTRIES:
            raise ValidationFailed("We do not work in this country yet.", code="unknown_country")
        return cls(
            id=organisation_id,
            kind=kind,
            code=code,
            legal_type=legal_type,
            name=name,
            tax_id=tax_id,
            country=country,
            phone=phone_number(phone, country),
            email=email_address(email) if email else None,
            address=address,
            status=OrganisationStatus.PENDING,
            kyc_level=UNCHECKED,
            limits={},
            version=1,
            created_at=now,
            updated_at=now,
            registered_by=registered_by,
        )

    def open_for_business(self, now: datetime) -> None:
        """For the operator's own organisation, which nobody else approves."""
        if self.kind is not OrganisationKind.OPERATOR:
            raise ValueError("only the operator approves itself")
        self.status = OrganisationStatus.ACTIVE
        self.updated_at = now

    def decide(self, decision: Decision, expected_version: int, by: UUID, now: datetime) -> None:
        """What the operations team decides about a seller. An active one holds its tax number
        alone. A rejected or suspended one does not, so that the business can register again.
        Whoever registered it does not also let it in."""
        if self.version != expected_version:
            raise StaleVersion
        if by == self.registered_by and MOVES[decision][1] is OrganisationStatus.ACTIVE:
            raise Forbidden(
                "You registered this seller, so a colleague has to approve it.",
                code="registered_by_you",
            )
        needed, following = MOVES[decision]
        if self.status is not needed:
            raise Conflict(
                "This is not possible in the seller's current state.",
                code="not_possible_in_this_state",
                details={"status": self.status.value},
            )
        self.status = following
        if decision is Decision.REJECTED:
            self.tax_id = None
        holds_number = following is OrganisationStatus.ACTIVE and self.tax_id is not None
        self.kyc_level = CHECKED if holds_number else UNCHECKED
        self.version += 1
        self.updated_at = now

    def revise(self, expected_version: int, changes: Mapping[str, Any], now: datetime) -> None:
        """Changes the given fields and keeps the others."""
        if unknown := changes.keys() - EDITABLE:
            raise ValueError(f"{', '.join(sorted(unknown))} cannot be edited")
        if self.version != expected_version:
            raise StaleVersion
        if self.status is OrganisationStatus.CLOSED:
            raise Conflict("This organisation is closed.", code="organisation_closed")
        if "tax_id" in changes and self._tax_id_is_checked:
            raise Conflict(
                "The tax number has been checked. The operations team can change it.",
                code="tax_number_checked",
            )
        for name, value in changes.items():
            setattr(self, name, self._cleaned(name, value))
        self.version += 1
        self.updated_at = now

    @property
    def _tax_id_is_checked(self) -> bool:
        approved_with_it = self.tax_id is not None and self.status is not OrganisationStatus.PENDING
        return self.kyc_level > 0 or approved_with_it

    def _cleaned(self, name: str, value: Any) -> Any:
        if name == "phone":
            return phone_number(value, self.country)
        if name == "email":
            return email_address(value) if value else None
        return value

    def snapshot(self) -> dict[str, Any]:
        return {"kind": self.kind.value, "status": self.status.value, "kyc_level": self.kyc_level}
